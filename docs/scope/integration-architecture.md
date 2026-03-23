# Integration Architecture Document
# Employee Scheduling System

**Version:** 1.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-001  

---

## Table of Contents

1. [Integration Landscape](#1-integration-landscape)
2. [Central Authentication Integration](#2-central-authentication-integration)
3. [NATS Messaging — Hiring System Sync](#3-nats-messaging--hiring-system-sync)
4. [POS Integration](#4-pos-integration)
5. [Calendar Integration (iCal)](#5-calendar-integration-ical)
6. [Payroll Integration](#6-payroll-integration)
7. [Push Notification Integration (FCM)](#7-push-notification-integration-fcm)
8. [SMS & Email Integration](#8-sms--email-integration)
9. [WebSocket / Real-Time Integration](#9-websocket--real-time-integration)
10. [Data Consistency & Reliability Patterns](#10-data-consistency--reliability-patterns)
11. [Security Architecture](#11-security-architecture)
12. [Error Handling & Monitoring](#12-error-handling--monitoring)
13. [Integration Contract Specifications](#13-integration-contract-specifications)

---

## 1. Integration Landscape

### 1.1 System Context Diagram

```
                    ┌──────────────────┐
                    │   Central Auth   │
                    │   (JWT/JWKS)     │
                    └────────┬─────────┘
                             │ JWT Validation
                             ▼
┌──────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   Hiring     ├───►│   SCHEDULING     │◄───┤   Frontend       │
│   System     │NATS│   MICROSERVICE   │REST│   (Next.js)      │
└──────────────┘    └──┬─────┬─────┬───┘    └──────────────────┘
                       │     │     │
              ┌────────┘     │     └────────┐
              ▼              ▼              ▼
    ┌──────────────┐ ┌────────────┐ ┌────────────────┐
    │  POS Systems │ │ Payroll    │ │ Calendar       │
    │  (Toast,     │ │ (Gusto,    │ │ (Google, Apple,│
    │   Square)    │ │  Toast)    │ │  Outlook)      │
    └──────────────┘ └────────────┘ └────────────────┘

         ┌───────────────────────────────────┐
         │        Notification Services       │
         │  ┌─────┐  ┌───────┐  ┌──────┐    │
         │  │ FCM │  │Twilio │  │ SES/ │    │
         │  │     │  │/Vonage│  │SendGrid│   │
         │  └─────┘  └───────┘  └──────┘    │
         └───────────────────────────────────┘
```

### 1.2 Integration Summary

| Integration | Protocol | Direction | Auth Method | Criticality |
|-------------|----------|-----------|-------------|-------------|
| Central Auth | HTTPS (JWKS) | Consume | N/A (public keys) | Critical |
| Hiring System | NATS JetStream | Consume | mTLS / NKey | Critical |
| Frontend / Mobile | REST + WebSocket | Bidirectional | JWT Bearer | Critical |
| POS Systems | REST Polling / Webhook | Consume | OAuth2 / API Key | Medium |
| Calendar | iCal Feed (HTTP) | Expose | Token-in-URL | Low |
| Payroll | REST / File Export | Produce | OAuth2 / API Key | Medium |
| FCM | HTTPS | Produce | Service Account | High |
| SMS (Twilio) | HTTPS | Produce | Account SID + Token | Medium |
| Email (SES/SendGrid) | HTTPS/SMTP | Produce | API Key | Medium |
| WebSocket | WSS (Pusher protocol) | Produce | JWT (initial auth) | High |

---

## 2. Central Authentication Integration

### 2.1 Architecture

The Scheduling Service delegates ALL authentication to the Central Auth Service. It never stores passwords, issues tokens, or manages login flows.

```
User → Central Auth → JWT issued → Request to Scheduling API
                                      ↓
                                AuthenticateJWT Middleware
                                      ↓
                              Validate signature via JWKS
                                      ↓
                              Extract claims (user, org, roles)
                                      ↓
                              Resolve local employee record
```

### 2.2 JWKS Integration

```
Central Auth JWKS Endpoint: https://auth.example.com/.well-known/jwks.json

Cache Strategy:
- Cache JWKS keys in Redis for 1 hour
- On validation failure with cached key → refetch JWKS and retry
- Fallback: if JWKS endpoint unavailable, use cached keys for up to 24 hours
- Alert if JWKS endpoint down > 5 minutes
```

### 2.3 Token Refresh Flow

```
1. Frontend/Mobile stores access token + refresh token
2. Access token expires (short-lived: 15-60 min)
3. Client sends refresh token to Central Auth → new access token
4. Client uses new access token against Scheduling API
5. Scheduling API only validates access tokens (never handles refresh)
```

### 2.4 Service-to-Service Authentication

For internal service calls (e.g., NATS, health checks):

```
- NATS: mTLS certificates or NKey authentication
- Internal APIs: Service-specific JWT with limited scope
- Health endpoints: No auth required (network isolation)
```

### 2.5 Auto-Provisioning

When a JWT-authenticated user accesses the Scheduling Service for the first time and no local employee record exists:

```
1. Extract claims from JWT: sub, name, email, org_id
2. Create Employee with:
   - external_auth_id = sub
   - org_id = org_id claim
   - role = default (employee) unless specified in claims
   - status = active
3. If org not found → create Organization skeleton
4. Log auto-provisioning event
5. Employee can optionally be enriched by NATS employee sync later
```

---

## 3. NATS Messaging — Hiring System Sync

### 3.1 Connection Architecture

```
┌──────────────┐     NATS JetStream     ┌──────────────────┐
│   Hiring     │ ─── Subject: hiring.* ──► │   Scheduling     │
│   System     │                          │   Service        │
│   Publisher  │                          │   Consumer       │
└──────────────┘                          └──────────────────┘
                         │
                    ┌────┴────┐
                    │  NATS   │
                    │ Server  │
                    │ Cluster │
                    └─────────┘
```

### 3.2 JetStream Configuration

```yaml
stream:
  name: HIRING_EVENTS
  subjects:
    - "hiring.employee.>"
  retention: limits
  max_msgs: 1_000_000
  max_bytes: 1GB
  max_age: 72h            # 3 days retention
  storage: file
  num_replicas: 3          # HA replication
  discard: old

consumer:
  name: scheduling-service
  durable_name: scheduling-consumer
  deliver_policy: all      # Replay all on first connect
  ack_policy: explicit     # Manual ACK required
  ack_wait: 30s            # ACK timeout
  max_deliver: 4           # 1 initial + 3 retries
  filter_subjects:
    - "hiring.employee.created"
    - "hiring.employee.updated"
    - "hiring.employee.deactivated"
    - "hiring.employee.role_changed"
    - "hiring.employee.location_assigned"
```

### 3.3 Event Schemas

#### hiring.employee.created (v1.0)

```json
{
  "event_id": "evt_a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "event_type": "hiring.employee.created",
  "version": "1.0",
  "timestamp": "2026-03-23T10:00:00.000Z",
  "source": "hiring-service",
  "org_id": "org_uuid",
  "payload": {
    "hiring_employee_id": "hire_emp_uuid",
    "auth_id": "auth_user_uuid",
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane.doe@example.com",
    "phone": "+14155551234",
    "positions": [
      { "name": "Server", "wage": 15.50 }
    ],
    "locations": [
      { "hiring_location_id": "loc_uuid", "name": "Downtown Branch" }
    ],
    "pay_type": "hourly",
    "hourly_rate": 15.50,
    "hire_date": "2026-03-20",
    "status": "active"
  }
}
```

#### hiring.employee.updated (v1.0)

```json
{
  "event_id": "evt_uuid",
  "event_type": "hiring.employee.updated",
  "version": "1.0",
  "timestamp": "2026-03-23T11:00:00.000Z",
  "source": "hiring-service",
  "org_id": "org_uuid",
  "payload": {
    "hiring_employee_id": "hire_emp_uuid",
    "changed_fields": ["phone", "hourly_rate"],
    "current_data": {
      "hiring_employee_id": "hire_emp_uuid",
      "phone": "+14155559876",
      "hourly_rate": 16.00
    }
  }
}
```

#### hiring.employee.deactivated (v1.0)

```json
{
  "event_id": "evt_uuid",
  "event_type": "hiring.employee.deactivated",
  "version": "1.0",
  "timestamp": "2026-03-23T12:00:00.000Z",
  "source": "hiring-service",
  "org_id": "org_uuid",
  "payload": {
    "hiring_employee_id": "hire_emp_uuid",
    "reason": "termination",
    "effective_date": "2026-03-25"
  }
}
```

#### hiring.employee.role_changed (v1.0)

```json
{
  "event_id": "evt_uuid",
  "event_type": "hiring.employee.role_changed",
  "version": "1.0",
  "timestamp": "2026-03-23T13:00:00.000Z",
  "source": "hiring-service",
  "org_id": "org_uuid",
  "payload": {
    "hiring_employee_id": "hire_emp_uuid",
    "previous_role": "employee",
    "new_role": "manager",
    "previous_positions": [{ "name": "Server" }],
    "new_positions": [{ "name": "Shift Lead", "wage": 18.00 }]
  }
}
```

#### hiring.employee.location_assigned (v1.0)

```json
{
  "event_id": "evt_uuid",
  "event_type": "hiring.employee.location_assigned",
  "version": "1.0",
  "timestamp": "2026-03-23T14:00:00.000Z",
  "source": "hiring-service",
  "org_id": "org_uuid",
  "payload": {
    "hiring_employee_id": "hire_emp_uuid",
    "action": "assigned",
    "location": {
      "hiring_location_id": "loc_uuid",
      "name": "Uptown Branch"
    }
  }
}
```

### 3.4 Event Processing Pipeline

```
┌──────────┐    ┌─────────────┐    ┌──────────────┐    ┌──────────────┐
│  NATS    │───►│ Deserialize │───►│ Idempotency  │───►│ Event Handler│
│ Consumer │    │ + Validate  │    │   Check      │    │  (by type)   │
└──────────┘    └─────────────┘    └──────────────┘    └──────┬───────┘
                                                              │
                                                              ▼
                                                   ┌──────────────────┐
                                                   │ Upsert Employee  │
                                                   │ + Associations   │
                                                   │ (DB Transaction) │
                                                   └────────┬─────────┘
                                                            │
                                              ┌─────────────┼────────────┐
                                              ▼             ▼            ▼
                                        ┌──────────┐ ┌──────────┐ ┌─────────┐
                                        │ Record   │ │  ACK     │ │ Log     │
                                        │ Event ID │ │  Message │ │ Sync    │
                                        └──────────┘ └──────────┘ └─────────┘
```

### 3.5 Idempotency Table

```sql
CREATE TABLE processed_events (
    event_id UUID PRIMARY KEY,
    event_type VARCHAR(100) NOT NULL,
    processed_at TIMESTAMP NOT NULL DEFAULT NOW(),
    result VARCHAR(20) NOT NULL DEFAULT 'success',
    INDEX idx_processed_type (event_type, processed_at)
);
```

### 3.6 Location Mapping

Since the Hiring System has its own location identifiers, a mapping table is needed:

```sql
CREATE TABLE location_mappings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    hiring_location_id VARCHAR(255) NOT NULL,
    scheduling_location_id UUID NOT NULL REFERENCES locations(id),
    UNIQUE(org_id, hiring_location_id)
);
```

If a NATS event references a location not yet mapped:
1. Create the location in the Scheduling System
2. Auto-generate the mapping
3. Admin can subsequently edit/merge locations

### 3.7 Failure & Recovery

| Scenario | Behavior |
|----------|----------|
| NATS server unreachable | Reconnect with exponential backoff (1s, 2s, 4s, 8s... max 60s) |
| Event deserialization failure | NACK, log error, after 3 attempts → DLQ |
| DB transaction failure (transient) | Retry 3x with 1s delay |
| DB transaction failure (permanent) | NACK → DLQ, alert admin |
| Duplicate event_id | ACK immediately, skip processing |
| Unknown event_type | ACK (ignore), log warning |
| Schema version mismatch | ACK + log warning; process if backward-compatible fields present |

### 3.8 Dead Letter Queue

```
Subject: scheduling.dlq
Consumer: dlq-processor (manual only)

DLQ Entry:
{
  "original_subject": "hiring.employee.created",
  "original_event": { ... },
  "failure_reason": "Database constraint violation: duplicate email",
  "attempts": 4,
  "first_attempt": "2026-03-23T10:00:00Z",
  "last_attempt": "2026-03-23T10:03:00Z"
}

Admin tools:
- View DLQ messages (paginated)
- Replay individual messages
- Bulk replay
- Purge acknowledged DLQ messages
```

---

## 4. POS Integration

### 4.1 Adapter Pattern

```
┌─────────────────┐
│  POSAdapter      │ ◄── Interface / Contract
│  (interface)     │
├─────────────────┤
│ + syncSales()   │
│ + getRevenue()  │
│ + validateConn()│
└────────┬────────┘
         │
    ┌────┼────────────┐
    ▼    ▼            ▼
┌───────┐ ┌────────┐ ┌──────────┐
│ Toast │ │ Square │ │ Clover   │
│Adapter│ │Adapter │ │Adapter   │
└───────┘ └────────┘ └──────────┘
```

### 4.2 Data Flow

```
1. Scheduled job runs every 4 hours (configurable per location)
2. POSAdapter → fetch sales data from POS API for time window
3. Map POS revenue to location + time period
4. Upsert revenue records in scheduling DB
5. Recalculate labor-to-revenue ratio
6. Trigger LaborCostUpdated event if significant change
```

### 4.3 POS Connection Config

```json
{
  "provider": "toast",
  "credentials": {
    "client_id": "encrypted",
    "client_secret": "encrypted",
    "restaurant_guid": "abc123"
  },
  "sync_settings": {
    "enabled": true,
    "interval_hours": 4,
    "sync_history_days": 30,
    "revenue_mapping": "net_sales"
  }
}
```

Credentials stored encrypted (AES-256-GCM) in `integration_configs` table.

### 4.4 Supported POS Systems

| Provider | Auth | Data Available | SRS Ref |
|----------|------|----------------|---------|
| Toast | OAuth2 | Sales, items, labor | FR-INT-004 |
| Square | OAuth2 | Sales, items | FR-INT-004 |
| Clover | OAuth2 | Sales, items | FR-INT-004 |

---

## 5. Calendar Integration (iCal)

### 5.1 iCal Feed Architecture

```
Employee → Settings → Generate iCal Feed URL
                      ↓
  https://api.scheduling.example.com/api/v1/calendar/ical/{token}.ics
                      ↓
  Token validated → Employee resolved → Generate .ics
                      ↓
  Calendar client (Google/Apple/Outlook) polls every 1-24 hours
```

### 5.2 iCal Token

```sql
-- Token per employee, stored in employees table or separate tokens table
ALTER TABLE employees ADD COLUMN ical_token VARCHAR(64) UNIQUE;
```

- Token: 64-character random hex string (cryptographically secure)
- Regeneration: old token immediately revoked, new token issued
- No JWT required — token acts as bearer for this specific endpoint
- Rate limited: 10 requests per 5 minutes per token

### 5.3 iCal Feed Content (RFC 5545)

```
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//SchedulingSystem//EN
CALSCALE:GREGORIAN
METHOD:PUBLISH
X-WR-CALNAME:{Employee Name} - Work Schedule
X-WR-TIMEZONE:{Employee Timezone}

BEGIN:VEVENT
UID:shift-{shift_uuid}@scheduling.example.com
DTSTART;TZID={tz}:{start_at}
DTEND;TZID={tz}:{end_at}
SUMMARY:{Position Name} @ {Location Name}
DESCRIPTION:Position: {position}\nLocation: {location}\nNotes: {notes}
LOCATION:{location_address}
STATUS:CONFIRMED
END:VEVENT

...repeat for all shifts within rolling 60-day window (past 30 + future 30)
END:VCALENDAR
```

### 5.4 Security Considerations

- Token-based access (no auth headers — required by calendar clients)
- Tokens long and random (256-bit entropy minimum)
- Rate limited per token
- Feed only exposes: shift times, position, location (no sensitive data)
- Token revocation on employee deactivation
- No PII in feed beyond what's visible on a calendar invite

---

## 6. Payroll Integration

### 6.1 Export Architecture

```
Manager → Export Timesheets → Select Pay Period + Format
                               ↓
                        ExportTimesheets Job
                               ↓
                    ┌──────────┴──────────┐
                    ▼                     ▼
             CSV/PDF Export       API Provider Sync
             (stored in S3)      (Gusto, Toast Payroll)
                    ↓                     ↓
             Download via         Confirmation response
             signed URL           with sync status
```

### 6.2 Export Data Schema

| Field | Type | Description |
|-------|------|-------------|
| employee_id | UUID | Internal employee ID |
| employee_name | String | Full name |
| external_id | String | Payroll provider ID |
| pay_period_start | Date | Period start |
| pay_period_end | Date | Period end |
| regular_hours | Decimal | Regular worked hours |
| overtime_hours | Decimal | OT hours (per rule) |
| double_overtime_hours | Decimal | Double OT if applicable |
| break_hours | Decimal | Unpaid break time |
| pto_hours | Decimal | PTO hours used |
| holiday_hours | Decimal | Holiday hours |
| total_hours | Decimal | Grand total |
| regular_pay | Decimal | Regular hours × rate |
| overtime_pay | Decimal | OT hours × 1.5× rate |
| holiday_pay | Decimal | Holiday premium pay |
| total_pay | Decimal | Gross pay |
| tips | Decimal | Reported tips (if POS integrated) |
| location | String | Primary work location |
| position | String | Primary position |

### 6.3 Provider Sync Protocol

#### Gusto Integration

```
1. Admin connects via OAuth2 (Gusto Partner API)
2. Map employees: scheduling employee ↔ Gusto employee
3. On export: POST /v1/companies/{id}/payrolls with timesheet data
4. Response: payroll confirmation + discrepancy warnings
5. Admin reviews and confirms
```

#### Toast Payroll Integration

```
1. Same OAuth2 connection as POS integration
2. Employee mapping via Toast employee GUID
3. Export via Toast Payroll API endpoints
4. Two-way sync: import pay rates from Toast
```

### 6.4 Pay Period Configuration

```json
{
  "frequency": "biweekly",       // weekly, biweekly, semimonthly, monthly
  "start_day": "monday",         // For weekly/biweekly
  "start_dates": [1, 16],        // For semimonthly
  "overtime_period": "weekly",   // weekly, daily, per_pay_period
  "week_start": "sunday"         // For overtime calculations
}
```

---

## 7. Push Notification Integration (FCM)

### 7.1 Architecture

```
Domain Event → NotificationDispatcher → PushChannel
                                           ↓
                                    FCM HTTP v1 API
                                 (POST /v1/projects/{id}/messages:send)
                                           ↓
                              ┌────────────┴────────────┐
                              ▼                         ▼
                        iOS (APNs)              Android (FCM)
```

### 7.2 Device Registration

```
Mobile App → POST /api/v1/devices
{
  "fcm_token": "f45kR3...",
  "platform": "ios",      // ios | android
  "device_id": "unique_device_identifier"
}

// Stored in:
CREATE TABLE device_tokens (
    id UUID PRIMARY KEY,
    employee_id UUID NOT NULL REFERENCES employees(id),
    fcm_token TEXT NOT NULL,
    platform VARCHAR(10) NOT NULL,
    device_id VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    UNIQUE(fcm_token)
);
```

### 7.3 Message Payload Format

```json
{
  "message": {
    "token": "device_fcm_token",
    "notification": {
      "title": "New Schedule Published",
      "body": "Your schedule for March 24-30 is now available."
    },
    "data": {
      "type": "schedule_published",
      "schedule_id": "uuid",
      "deep_link": "/schedule?week=2026-03-24"
    },
    "android": {
      "priority": "high",
      "notification": {
        "channel_id": "schedule_updates",
        "click_action": "OPEN_SCHEDULE"
      }
    },
    "apns": {
      "payload": {
        "aps": {
          "badge": 5,
          "sound": "default",
          "category": "SCHEDULE"
        }
      }
    }
  }
}
```

### 7.4 Token Lifecycle Management

- On `NotRegistered` error → mark token as inactive, remove from future sends
- On `MismatchSenderId` → delete token
- Token refresh: app sends updated token → upsert by device_id
- Cleanup: remove inactive tokens older than 90 days

---

## 8. SMS & Email Integration

### 8.1 SMS (Twilio/Vonage)

```
Use Case: Critical notifications when push fails, shift reminders
Provider: Twilio (primary), Vonage (fallback)

Configuration:
  TWILIO_SID=AC...
  TWILIO_TOKEN=encrypted
  TWILIO_FROM=+1234567890

Delivery:
  NotificationDispatcher → SmsChannel → Twilio REST API
  Rate limit: 1 SMS/second (per Twilio)
  Cost tracking: log each SMS with cost estimate
```

### 8.2 Email (SES/SendGrid)

```
Use Case: Shift summaries, weekly schedule, timesheet approvals
Provider: Amazon SES (primary), SendGrid (alternative)

Configuration:
  MAIL_MAILER=ses
  AWS_SES_REGION=us-east-1

Templates:
  - schedule_published: Weekly schedule summary
  - shift_reminder: Individual shift reminder
  - timesheet_pending: Timesheet needs approval
  - pto_approved: Leave request approved/denied
  - document_expiring: Document expiration alert

All emails use responsive HTML templates stored in:
  resources/views/emails/
```

---

## 9. WebSocket / Real-Time Integration

### 9.1 Architecture

```
Laravel Backend ── Redis ──► Laravel Reverb / Pusher
                                     │
                                     ▼
                            WebSocket connections
                           ┌────────┴────────┐
                           ▼                 ▼
                       Next.js           Flutter App
                     (Laravel Echo)    (pusher_client)
```

### 9.2 Channel Definitions

| Channel | Type | Who Subscribes | Events |
|---------|------|---------------|--------|
| `private-org.{orgId}` | Private | All org members | org-wide announcements |
| `private-user.{employeeId}` | Private | Individual employee | personal notifications, shift updates |
| `private-location.{locationId}` | Private | Location managers + employees | schedule changes, coverage alerts |
| `private-conversation.{conversationId}` | Private | Conversation members | new messages, typing indicators |
| `presence-shift.{shiftId}` | Presence | Clocked-in employees | real-time attendance |

### 9.3 Event Payloads

#### ScheduleUpdated

```json
{
  "event": "schedule.updated",
  "channel": "private-location.{locationId}",
  "data": {
    "schedule_id": "uuid",
    "type": "shift_added|shift_removed|shift_modified|published",
    "shift": {
      "id": "uuid",
      "employee_id": "uuid",
      "start_at": "2026-03-24T09:00:00Z",
      "end_at": "2026-03-24T17:00:00Z"
    }
  }
}
```

#### NewMessage

```json
{
  "event": "message.new",
  "channel": "private-conversation.{conversationId}",
  "data": {
    "id": "uuid",
    "sender_id": "uuid",
    "sender_name": "Jane D.",
    "body": "Can you cover my shift?",
    "type": "text",
    "created_at": "2026-03-23T14:30:00Z"
  }
}
```

#### NotificationReceived

```json
{
  "event": "notification.new",
  "channel": "private-user.{employeeId}",
  "data": {
    "id": "uuid",
    "type": "shift_swap_request",
    "title": "Shift Swap Request",
    "body": "Jane D. wants to swap shifts with you",
    "action_url": "/swaps/{id}",
    "unread_count": 8
  }
}
```

### 9.4 Authorization

```
WebSocket connection → Authorization: Bearer {JWT}
Channel subscription → Backend validates:
  1. JWT valid
  2. User belongs to channel (org, location, conversation membership)
  3. Return auth signature for channel
```

---

## 10. Data Consistency & Reliability Patterns

### 10.1 Eventual Consistency Model

The scheduling system follows an **eventually consistent** model for cross-service data:

```
Hiring System → (NATS event, ~100ms-5s latency) → Scheduling System
POS System → (Polling, 4-hour interval) → Scheduling System
```

**Guarantee**: All NATS events processed within 30 seconds under normal conditions.  
**SLA**: No event lost (JetStream durable consumer with DLQ).

### 10.2 Saga Pattern (Shift Swap)

```
ShiftSwapSaga:
  Step 1: Create swap request (status: pending_target)
  Step 2: Target employee responds (status: pending_manager)
  Step 3: Manager approves (status: approved)
    → Compensating: If step 3 fails → revert steps 1-2
  Step 4: Update both shift assignments atomically (DB transaction)
    → Compensating: If step 4 fails → revert swap approval
  Step 5: Notify both employees + recalculate labor
```

### 10.3 Outbox Pattern (For Future NATS Publishing)

If the scheduling system needs to publish events:

```
DB Transaction:
  1. Update entity
  2. Insert event into outbox table

Background Job:
  1. Poll outbox for unsent events
  2. Publish to NATS
  3. Mark as sent

This ensures: DB change and event are atomically committed.
```

### 10.4 Retry & Circuit Breaker

| Integration | Retry Policy | Circuit Breaker |
|-------------|-------------|-----------------|
| Central Auth JWKS | 3x, 1s backoff | Open after 5 failures, half-open after 30s |
| NATS | Built-in (max_deliver: 4) | Reconnect with backoff |
| POS API | 3x, exponential backoff (1s, 2s, 4s) | Open after 10 failures, 5min half-open |
| FCM | 3x, 1s backoff | Open after 20 failures, 1min half-open |
| Twilio | 2x, 2s backoff | Open after 5 failures, 2min half-open |
| SES | 3x, 1s backoff | Open after 10 failures, 2min half-open |

---

## 11. Security Architecture

### 11.1 Encryption

| Data State | Method |
|-----------|--------|
| In transit | TLS 1.2+ (all HTTP, WSS, NATS) |
| At rest (DB) | PostgreSQL TDE or volume encryption |
| At rest (S3) | AES-256 SSE-S3 |
| Secrets | AES-256-GCM (integration credentials) |
| Tokens | Argon2id hash (PINs), SHA-256 (iCal tokens at rest) |

### 11.2 Network Security

```
Internet
  │
  ├── Load Balancer (TLS termination)
  │     │
  │     ├── API Gateway / Reverse Proxy
  │     │     ├── Rate limiting
  │     │     ├── WAF rules
  │     │     └── CORS enforcement
  │     │
  │     └── WebSocket Gateway
  │           └── JWT auth on connect
  │
  └── Private Network (VPC)
        ├── Scheduling Service (Laravel)
        ├── PostgreSQL (private subnet)
        ├── Redis (private subnet)
        ├── NATS (private subnet, mTLS)
        └── S3 (VPC endpoint)
```

### 11.3 Audit Logging

All sensitive operations logged to `audit_logs` table:

```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL,
    actor_id UUID NOT NULL,
    actor_type VARCHAR(20) NOT NULL, -- 'employee', 'system', 'nats'
    action VARCHAR(50) NOT NULL,     -- 'shift.created', 'timesheet.approved'
    entity_type VARCHAR(50) NOT NULL, -- 'shift', 'timesheet', etc.
    entity_id UUID NOT NULL,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_audit_org_entity (org_id, entity_type, entity_id),
    INDEX idx_audit_actor (actor_id, created_at)
);
```

### 11.4 Data Isolation

- **Multi-tenant**: All tables include `org_id`
- **Global scope**: Laravel global scope automatically applies `WHERE org_id = ?`
- **Index enforcement**: All queries require org_id in WHERE clause (enforced by scope)
- **No cross-tenant joins**: Queries never span organizations
- **Admin tools**: Separate admin panel with explicit org selection (not in API)

---

## 12. Error Handling & Monitoring

### 12.1 Integration Health Checks

```
GET /api/v1/health
{
  "status": "healthy",
  "checks": {
    "database": "ok",
    "redis": "ok",
    "nats": "ok",
    "s3": "ok",
    "central_auth": "ok"
  },
  "timestamp": "2026-03-23T10:00:00Z"
}
```

### 12.2 Alerting Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| NATS consumer lag | > 100 messages | > 1000 messages |
| DLQ messages | > 0 | > 10 |
| FCM delivery failure rate | > 5% | > 15% |
| API error rate (5xx) | > 1% | > 5% |
| JWT validation failure rate | > 5% | > 20% |
| DB connection pool usage | > 70% | > 90% |
| Queue job failure rate | > 2% | > 10% |
| API latency (p95) | > 500ms | > 2s |

### 12.3 Structured Logging

```json
{
  "level": "info",
  "message": "NATS event processed",
  "context": {
    "event_id": "evt_uuid",
    "event_type": "hiring.employee.created",
    "org_id": "org_uuid",
    "employee_id": "emp_uuid",
    "processing_time_ms": 45,
    "timestamp": "2026-03-23T10:00:00Z"
  }
}
```

All integrations log: request/response times, success/failure status, retry counts, correlation IDs.

---

## 13. Integration Contract Specifications

### 13.1 Central Auth Contract

**Provider**: Central Auth Service  
**Consumer**: Scheduling Service

| Contract | Specification |
|----------|--------------|
| JWKS endpoint | Must return RS256 public keys in JWKS format |
| JWT issuer | Must match configured ISS claim |
| JWT claims | Must include: sub, org_id, roles[], email |
| Key rotation | 24-hour overlap for old key validity |
| Uptime SLA | 99.9% for JWKS endpoint |

### 13.2 Hiring System Contract

**Provider**: Hiring System (NATS Publisher)  
**Consumer**: Scheduling Service (NATS Subscriber)

| Contract | Specification |
|----------|--------------|
| Event schema | JSON, versioned (version field) |
| Delivery guarantee | At-least-once (JetStream) |
| Event ordering | Per subject partition (per employee) |
| Schema evolution | Backward compatible (additive only) |
| Required fields | event_id, event_type, version, timestamp, org_id, payload |
| Unique identifiers | event_id globally unique, hiring_employee_id stable per employee |

### 13.3 Frontend Contract

**Provider**: Scheduling Service  
**Consumer**: Next.js Frontend, Flutter Mobile

| Contract | Specification |
|----------|--------------|
| API format | JSON, UTF-8 |
| Pagination | Cursor-based or offset (page, per_page) |
| Error format | `{ "message": "...", "errors": { "field": ["..."] } }` |
| Date format | ISO 8601 (UTC in responses) |
| ID format | UUID v4 |
| Auth | Bearer JWT in Authorization header |
| WebSocket | Pusher protocol (private/presence channels) |
| Versioning | URL path: /api/v1/, /api/v2/ |
| Rate limit headers | X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset |

---

*End of Integration Architecture Document*  
*Version 1.0 — March 23, 2026*
