# Integration Architecture Document
# Restaurant Employee Scheduling System

**Version:** 3.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-004  

---

## Table of Contents

1. [Integration Landscape](#1-integration-landscape)
2. [Authentication (via pizzasys — Central Auth Service)](#2-authentication-via-pizzasys--central-auth-service)
3. [NATS Messaging — Hiring System Sync](#3-nats-messaging--hiring-system-sync)
4. [Calendar Integration (iCal)](#4-calendar-integration-ical)
5. [Payroll Integration (Future Phase)](#5-payroll-integration-future-phase)
6. [Push Notification Integration (FCM)](#6-push-notification-integration-fcm)
7. [SMS & Email Integration](#7-sms--email-integration)
8. [WebSocket / Real-Time Integration](#8-websocket--real-time-integration)
9. [Data Consistency & Reliability Patterns](#9-data-consistency--reliability-patterns)
10. [Security Architecture](#10-security-architecture)
11. [Error Handling & Monitoring](#11-error-handling--monitoring)
12. [Integration Contract Specifications](#12-integration-contract-specifications)

---

## 1. Integration Landscape

This document describes the integration architecture for a **restaurant employee scheduling system**. The system manages shift scheduling, time tracking, availability, and team communication for restaurant operations including front-of-house, back-of-house, and management staff across single or multi-location restaurant groups.

### 1.1 System Context Diagram

```
                              ┌──────────────────────────┐
                              │       pizzasys            │
                              │   (Central Auth Service)  │
                              │   - User management       │
                              │   - Token issuance        │
                              │   - Token verification    │
                              │   - RBAC management       │
                              └───┬──────────────┬────────┘
                     Token Verify │              │ Login API
                     (service-to- │              │ (direct from
                      service)    │              │  clients)
                                  │              │
┌──────────────┐    ┌─────────────┴──────────┐   │  ┌──────────────────┐
│   Hiring     ├───►│    SCHEDULING SYSTEM   │   │  │   Frontend       │
│   System     │NATS│  (Laravel Microservice)│   └──┤   (Next.js)      │
└──────────────┘    └──┬──────────┬──────────┘      └──────────────────┘
                       │          │       ▲  ▲                │
              ┌────────┘          └───┐   │  │                │
              ▼                       ▼   │  │                │
    ┌──────────────────┐  ┌────────────┐  │  │               │
    │ Calendar         │  │ Mobile App │──┘  │               │
    │ (Google, Apple,  │  │ (Flutter)  │     │  Login via    │
    │  Outlook)        │  └────────────┘     │  pizzasys     │
    └──────────────────┘                     │
                                             │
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
| pizzasys (Auth Service) | REST (HTTPS) | Bidirectional | ServiceClient token | Critical |
| Hiring System | NATS JetStream | Consume | mTLS / NKey | Critical |
| Frontend (Next.js) | REST + WebSocket | Bidirectional | Bearer token (issued by pizzasys) | Critical |
| Mobile (Flutter) | REST + WebSocket | Bidirectional | Bearer token (issued by pizzasys) | Critical |
| Calendar | iCal Feed (HTTP) | Expose | Token-in-URL | Low |
| FCM | HTTPS | Produce | Service Account | High |
| SMS (Twilio) | HTTPS | Produce | Account SID + Token | Medium |
| Email (SES/SendGrid) | HTTPS/SMTP | Produce | API Key | Medium |
| WebSocket | WSS (Reverb/Pusher protocol) | Produce | Bearer token (initial auth) | High |
| Payroll (Future) | REST | Produce | TBD | Future Phase |

---

## 2. Authentication (via pizzasys — Central Auth Service)

The scheduling system delegates all authentication to **pizzasys** (RnD-Experts-Team/pizzasys), the central auth service. The scheduling service is a **consumer service** following the sensors-app integration pattern — it does NOT manage users, passwords, or tokens directly.

### 2.1 Architecture Overview

- **pizzasys** is the central auth service built with Laravel Sanctum + Spatie Permission
- It manages: users, roles, permissions, Sanctum tokens, OTP-based password reset, service clients
- The scheduling service validates every API request by calling pizzasys for token introspection
- Clients (frontend, mobile) authenticate directly with pizzasys to obtain Bearer tokens

### 2.2 Login Flow (Frontend + Mobile → pizzasys)

Clients call pizzasys directly — the scheduling service is NOT involved in the login process.

```
Frontend / Mobile App
  │
  ├── POST pizzasys /api/v1/auth/login
  │   Body: {
  │     email: "user@example.com",
  │     password: "...",
  │     client_type: "web" | "mobile",
  │     device: { device_id, platform, model, os_version, app_version },  // mobile only
  │     fcm_token: "..."  // required for mobile
  │   }
  │
  ├── Response (200 OK):
  │   {
  │     user: { id, name, email, roles, permissions, stores },
  │     token: "Bearer token (Sanctum personal access token)",
  │     token_type: "Bearer"
  │   }
  │
  └── Client stores token → includes as Authorization: Bearer {token} on all scheduling API calls
```

### 2.3 Token Validation (Scheduling Backend — AuthTokenStoreScopeMiddleware)

Every API request to the scheduling service is validated by `AuthTokenStoreScopeMiddleware`:

```
Client Request (with Bearer token)
  │
  ▼
┌─────────────────────────────────────────┐
│  AuthTokenStoreScopeMiddleware           │
│  (alias: auth.token.store)              │
├─────────────────────────────────────────┤
│  1. Extract Bearer token from header     │
│  2. Check Redis cache (30s TTL)          │
│     ├── Cache HIT → use cached result    │
│     └── Cache MISS ↓                     │
│  3. Call pizzasys POST /api/v1/auth/     │
│     token-verify                         │
│     - Auth: Bearer {service_call_token}  │
│     - Body: {                            │
│         service: "scheduling-service",   │
│         token: "{user_bearer_token}",    │
│         method: "GET|POST|...",          │
│         path: "/api/v1/schedules",       │
│         route_name: "schedules.index",   │
│         store_context: {                 │
│           path: {}, query: {}, body: {}  │
│         }                                │
│       }                                  │
│  4. pizzasys returns:                    │
│     {                                    │
│       active: true/false,                │
│       roles: ["Manager", ...],           │
│       permissions: ["scheduling.view"],  │
│       user: { id, name, email },         │
│       ext: { authorized: true/false }    │
│     }                                    │
│  5. Cache result in Redis (30s TTL)      │
│  6. Enforce: active=true AND             │
│     ext.authorized=true                  │
│  7. Inject user_id, roles, permissions   │
│     into request attributes              │
├─────────────────────────────────────────┤
│  401 if token invalid/expired            │
│  403 if not authorized for this route    │
└────────────────┬────────────────────────┘
                 │
                 ▼
         Controller handles request
```

### 2.4 Service-to-Service Authentication

The scheduling service authenticates with pizzasys using a **ServiceClient** identity:

| Aspect | Detail |
|--------|--------|
| **Registration** | Scheduling is registered as a ServiceClient in pizzasys (`scheduling-service`) |
| **Token Format** | `base64(random_bytes(48))` — stored as SHA-256 hash in pizzasys |
| **Config** | Plaintext token stored in scheduling's `.env` as `AUTH_SERVER_CALL_TOKEN` |
| **Auth Header** | `Authorization: Bearer {service_call_token}` on all `/token-verify` calls |
| **Validation** | pizzasys `ServiceCallerAuthenticator` checks: token hash match, service name, is_active, expiry |
| **Rotation** | Rotate via pizzasys admin API → update scheduling's environment variable |

### 2.5 Role-Based Access Control

| Aspect | Detail |
|--------|--------|
| **Management** | Roles and permissions are created and assigned in pizzasys (Spatie Laravel Permission) |
| **Store Scoping** | Multi-tenant: roles scoped to stores via `UserRoleStore` pivot in pizzasys |
| **Delivery** | Role/permission arrays returned in the token-verify response |
| **Enforcement** | Scheduling enforces authorization locally via Laravel policies, gates, and middleware |
| **Super Roles** | `super-admin` role bypasses all authorization checks (configured in pizzasys `config/authz.php`) |
| **No Local Spatie** | Scheduling does NOT install Spatie Permission — it uses role/permission data from pizzasys |

### 2.6 Password Reset & Account Recovery

Handled entirely by pizzasys — the scheduling service has no involvement:

```
1. User clicks "Forgot Password" (on frontend or mobile)
2. POST pizzasys /api/v1/auth/forgot-password { email }
3. pizzasys sends OTP via email (OtpMail)
4. User enters OTP → POST pizzasys /api/v1/auth/reset-otp-verify { email, otp }
5. On verification → POST pizzasys /api/v1/auth/reset-password { email, otp, password, password_confirmation }
6. User logs in with new password via POST pizzasys /api/v1/auth/login
```

### 2.7 Correlation ID Propagation

All requests between scheduling and pizzasys include a `X-Correlation-Id` header for distributed tracing:
- Generated by the originating client or gateway
- Propagated through AuthTokenStoreScopeMiddleware to pizzasys
- Returned in response headers for end-to-end request tracing
- pizzasys `CorrelationIdMiddleware` ensures the header is always present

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

## 4. Calendar Integration (iCal)

### 4.1 iCal Feed Architecture

```
Employee → Settings → Generate iCal Feed URL
                      ↓
  https://api.scheduling.example.com/api/v1/calendar/ical/{token}.ics
                      ↓
  Token validated → Employee resolved → Generate .ics
                      ↓
  Calendar client (Google/Apple/Outlook) polls every 1-24 hours
```

### 4.2 iCal Token

```sql
-- Token per employee, stored in employees table or separate tokens table
ALTER TABLE employees ADD COLUMN ical_token VARCHAR(64) UNIQUE;
```

- Token: 64-character random hex string (cryptographically secure)
- Regeneration: old token immediately revoked, new token issued
- No pizzasys Bearer token required — the iCal token acts as a standalone bearer for this specific endpoint
- Rate limited: 10 requests per 5 minutes per token

### 4.3 iCal Feed Content (RFC 5545)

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

### 4.4 Security Considerations

- Token-based access (no auth headers — required by calendar clients)
- Tokens long and random (256-bit entropy minimum)
- Rate limited per token
- Feed only exposes: shift times, position, location (no sensitive data)
- Token revocation on employee deactivation
- No PII in feed beyond what's visible on a calendar invite

---

## 5. Payroll Integration (Future Phase)

Payroll processing will be handled via integration with a third-party payroll provider through their REST API in a future development phase. The scheduling system will expose approved timesheet data through standard API endpoints (`GET /api/v1/timesheets?status=approved`) that the payroll integration layer can consume. Detailed payroll integration specifications will be developed when this phase is prioritized.

---

## 6. Push Notification Integration (FCM)

### 6.1 Architecture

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

### 6.2 Device Registration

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

### 6.3 Message Payload Format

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

### 6.4 Token Lifecycle Management

- On `NotRegistered` error → mark token as inactive, remove from future sends
- On `MismatchSenderId` → delete token
- Token refresh: app sends updated token → upsert by device_id
- Cleanup: remove inactive tokens older than 90 days

---

## 7. SMS & Email Integration

### 7.1 SMS (Twilio/Vonage)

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

### 7.2 Email (SES/SendGrid)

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

## 8. WebSocket / Real-Time Integration

### 8.1 Architecture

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

### 8.2 Channel Definitions

| Channel | Type | Who Subscribes | Events |
|---------|------|---------------|--------|
| `private-org.{orgId}` | Private | All org members | org-wide announcements |
| `private-user.{employeeId}` | Private | Individual employee | personal notifications, shift updates |
| `private-location.{locationId}` | Private | Location managers + employees | schedule changes, coverage alerts |
| `private-conversation.{conversationId}` | Private | Conversation members | new messages, typing indicators |
| `presence-shift.{shiftId}` | Presence | Clocked-in employees | real-time attendance |

### 8.3 Event Payloads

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

### 8.4 Authorization

```
WebSocket connection → Authenticated via Bearer token (issued by pizzasys)
Channel subscription → Backend validates:
  1. Bearer token valid (verified via AuthTokenStoreScopeMiddleware)
  2. User belongs to channel (org, location, conversation membership)
  3. Return auth signature for channel
```

---

## 9. Data Consistency & Reliability Patterns

### 9.1 Eventual Consistency Model

The scheduling system follows an **eventually consistent** model for cross-service data:

```
Hiring System → (NATS event, ~100ms-5s latency) → Scheduling System
```

**Guarantee**: All NATS events processed within 30 seconds under normal conditions.  
**SLA**: No event lost (JetStream durable consumer with DLQ).

### 9.2 Saga Pattern (Shift Swap)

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

### 9.3 Outbox Pattern (For Future NATS Publishing)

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

### 9.4 Retry & Circuit Breaker

| Integration | Retry Policy | Circuit Breaker |
|-------------|-------------|------------------|
| NATS | Built-in (max_deliver: 4) | Reconnect with backoff |
| FCM | 3x, 1s backoff | Open after 20 failures, 1min half-open |
| Twilio | 2x, 2s backoff | Open after 5 failures, 2min half-open |
| SES | 3x, 1s backoff | Open after 10 failures, 2min half-open |

---

## 10. Security Architecture

### 10.1 Encryption

| Data State | Method |
|-----------|--------|
| In transit | TLS 1.2+ (all HTTP, WSS, NATS) |
| At rest (DB) | PostgreSQL TDE or volume encryption |
| At rest (S3) | AES-256 SSE-S3 |
| Secrets | AES-256-GCM (integration credentials) |
| Tokens | Argon2id hash (PINs), SHA-256 (iCal tokens at rest) |

### 10.2 Network Security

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
  │           └── Bearer token auth on connect
  │
  └── Private Network (VPC)
        ├── Scheduling Service (Laravel Microservice)
        ├── PostgreSQL (private subnet)
        ├── Redis (private subnet)
        ├── NATS (private subnet, mTLS)
        └── S3 (VPC endpoint)
```

### 10.3 Audit Logging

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

### 10.4 Data Isolation

- **Multi-tenant**: All tables include `org_id`
- **Global scope**: Laravel global scope automatically applies `WHERE org_id = ?`
- **Index enforcement**: All queries require org_id in WHERE clause (enforced by scope)
- **No cross-tenant joins**: Queries never span organizations
- **Admin tools**: Separate admin panel with explicit org selection (not in API)

---

## 11. Error Handling & Monitoring

### 11.1 Integration Health Checks

```
GET /api/v1/health
{
  "status": "healthy",
  "checks": {
    "database": "ok",
    "redis": "ok",
    "nats": "ok",
    "s3": "ok"
  },
  "timestamp": "2026-03-23T10:00:00Z"
}
```

### 11.2 Alerting Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| NATS consumer lag | > 100 messages | > 1000 messages |
| DLQ messages | > 0 | > 10 |
| FCM delivery failure rate | > 5% | > 15% |
| API error rate (5xx) | > 1% | > 5% |
| Auth failure rate | > 5% | > 20% |
| DB connection pool usage | > 70% | > 90% |
| Queue job failure rate | > 2% | > 10% |
| API latency (p95) | > 500ms | > 2s |
| Certification check failures | > 0 expiring in 7 days | > 0 expired |
| Peak coverage validation | < 90% staffed | < 75% staffed |

### 11.3 Structured Logging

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

## 12. Integration Contract Specifications

### 12.1 Hiring System Contract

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

### 12.2 Frontend Contract

**Provider**: Scheduling Service  
**Consumer**: Next.js Frontend, Flutter Mobile

| Contract | Specification |
|----------|--------------|
| API format | JSON, UTF-8 |
| Pagination | Cursor-based or offset (page, per_page) |
| Error format | `{ "message": "...", "errors": { "field": ["..."] } }` |
| Date format | ISO 8601 (UTC in responses) |
| ID format | UUID v4 |
| Auth (SPA) | Bearer token issued by pizzasys; validated via AuthTokenStoreScopeMiddleware |
| Auth (Mobile) | Bearer token issued by pizzasys via `Authorization: Bearer {token}` |
| WebSocket | Pusher protocol (private/presence channels), Bearer token auth |
| Versioning | URL path: /api/v1/, /api/v2/ |
| Rate limit headers | X-RateLimit-Limit, X-RateLimit-Remaining, X-RateLimit-Reset |

---

*End of Integration Architecture Document*  
