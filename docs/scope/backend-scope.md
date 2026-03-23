# Backend Scope Document
# Employee Scheduling System — Laravel Microservice

**Version:** 1.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Plan ID:** sched-2026-001  

---

## Table of Contents

1. [Service Architecture Overview](#1-service-architecture-overview)
2. [Authentication & Authorization](#2-authentication--authorization)
3. [RESTful API Endpoint Inventory](#3-restful-api-endpoint-inventory)
4. [Database Schema Design](#4-database-schema-design)
5. [NATS Integration](#5-nats-integration)
6. [Event-Driven Architecture](#6-event-driven-architecture)
7. [Caching Strategy](#7-caching-strategy)
8. [Queue & Job Processing](#8-queue--job-processing)
9. [Notification Service](#9-notification-service)
10. [File Storage](#10-file-storage)
11. [API Rate Limiting & Security](#11-api-rate-limiting--security)
12. [Testing Strategy](#12-testing-strategy)
13. [Traceability Matrix](#13-traceability-matrix)

---

## 1. Service Architecture Overview

### 1.1 Service Boundaries

The Scheduling Microservice is a **self-contained Laravel application** responsible for all workforce scheduling, time tracking, communication, and labor management functionality. It:

- **Owns**: Schedules, shifts, time entries, timesheets, messaging, tasks, documents, labor data, notifications
- **Consumes**: Authentication (Central Auth via JWT), Employee lifecycle events (Hiring System via NATS)
- **Exposes**: RESTful API (JSON), WebSocket events (Laravel Echo), iCal feeds

### 1.2 Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | Laravel | 11.x |
| Language | PHP | 8.3+ |
| Database | PostgreSQL | 16+ |
| Cache | Redis | 7+ |
| Queue | Laravel Queue + Redis | — |
| WebSocket | Laravel Reverb / Pusher protocol | — |
| Messaging | NATS JetStream | 2.x |
| File Storage | S3 (via Laravel Filesystem) | — |
| Search | PostgreSQL Full-Text / Meilisearch | — |
| Testing | PHPUnit + Pest | — |
| API Docs | OpenAPI 3.0 (L5-Swagger) | — |

### 1.3 Recommended Directory Structure (Domain-Driven)

```
app/
├── Domain/
│   ├── Scheduling/
│   │   ├── Models/         (Shift, Schedule, ShiftTemplate, ScheduleTemplate, DayPart, Tag)
│   │   ├── Services/       (ScheduleService, ConflictDetectionService, AutoAssignService)
│   │   ├── Actions/        (CreateShift, PublishSchedule, SwapShifts)
│   │   ├── DTOs/           (ShiftData, ScheduleData)
│   │   ├── Events/         (ShiftCreated, SchedulePublished)
│   │   ├── Listeners/      (NotifySchedulePublished, UpdateLaborCosts)
│   │   ├── Policies/       (ShiftPolicy, SchedulePolicy)
│   │   └── Rules/          (NoDoubleBooking, OvertimeThreshold)
│   ├── TimeTracking/
│   │   ├── Models/         (TimeEntry, BreakEntry)
│   │   ├── Services/       (ClockService, GeofenceService, TimesheetService)
│   │   ├── Actions/        (ClockIn, ClockOut, ApproveTimesheet)
│   │   ├── Events/         (EmployeeClockedIn, TimesheetApproved)
│   │   └── Jobs/           (AutoClockOutJob, DetectNoShowJob, DetectLateArrivalJob)
│   ├── Communication/
│   │   ├── Models/         (Conversation, Message, NewsfeedPage, NewsfeedPost, Announcement)
│   │   ├── Services/       (MessagingService, NewsfeedService)
│   │   └── Events/         (MessageSent, AnnouncementCreated)
│   ├── LaborCost/
│   │   ├── Models/         (Budget, Holiday, OvertimeRule, Revenue)
│   │   ├── Services/       (LaborCostService, OvertimeCalculator, BudgetService)
│   │   └── Actions/        (CalculateLaborCost, CheckBudget)
│   ├── Leave/
│   │   ├── Models/         (LeaveType, LeaveRequest, PTOBalance, Unavailability)
│   │   ├── Services/       (LeaveService, PTOAccrualService)
│   │   └── Actions/        (SubmitLeaveRequest, ApproveLeave)
│   ├── TaskManagement/
│   │   ├── Models/         (Task, TaskItem, TaskTemplate)
│   │   └── Services/       (TaskService)
│   ├── Document/
│   │   ├── Models/         (Document)
│   │   ├── Services/       (DocumentService)
│   │   └── Jobs/           (DocumentExpirationAlertJob)
│   ├── Employee/
│   │   ├── Models/         (Employee, EmployeeLocation, EmployeePosition)
│   │   ├── Services/       (EmployeeService, EmployeeSyncService)
│   │   └── Events/         (EmployeeSynced, EmployeeDeactivated)
│   ├── Organization/
│   │   ├── Models/         (Organization, Location, Position, Geofence)
│   │   └── Services/       (OrganizationService)
│   ├── Reporting/
│   │   ├── Services/       (PayrollReportService, LaborReportService, AttendanceReportService)
│   │   └── Exports/        (PayrollExport, TimesheetExport)
│   ├── Notification/
│   │   ├── Models/         (Notification, NotificationPreference)
│   │   ├── Services/       (NotificationDispatcher)
│   │   ├── Channels/       (PushChannel, SmsChannel, EmailChannel, DatabaseChannel)
│   │   └── Notifications/  (ShiftReminderNotification, SchedulePublishedNotification, etc.)
│   └── Integration/
│       ├── NATS/           (NATSSubscriber, EventHandlers)
│       ├── POS/            (POSAdapter, ToastAdapter, SquareAdapter)
│       ├── Payroll/        (PayrollAdapter, GustoAdapter)
│       └── Calendar/       (ICalFeedGenerator)
├── Http/
│   ├── Controllers/
│   │   └── Api/V1/         (One controller per domain resource)
│   ├── Middleware/
│   │   ├── AuthenticateJWT.php
│   │   ├── CheckRole.php
│   │   ├── CheckPermission.php
│   │   ├── EnsureOrganizationScope.php
│   │   └── RateLimitByRole.php
│   ├── Requests/           (Form Requests per endpoint)
│   └── Resources/          (API Resources per model)
├── Console/
│   └── Commands/           (Scheduled commands: PTO accrual, report generation, etc.)
└── Providers/
    └── DomainServiceProvider.php
```

### 1.4 API Versioning

- URL-based: `/api/v1/`, `/api/v2/`, etc.
- Backward compatibility maintained for 2 major versions
- Deprecation headers in responses for sunset endpoints
- Version negotiation via URL path (not headers)

---

## 2. Authentication & Authorization

### 2.1 JWT Validation Flow

```
Request → AuthenticateJWT Middleware
  1. Extract Bearer token from Authorization header
  2. Validate JWT signature against Central Auth public key (JWKS endpoint)
  3. Validate token expiry (exp claim)
  4. Validate token issuer (iss claim matches Central Auth)
  5. Validate token audience (aud claim includes scheduling service)
  6. Extract claims: sub (user_id), org_id, roles[], permissions[]
  7. Resolve Employee record from external_auth_id = sub
  8. If Employee not found → auto-provision from JWT claims (first login)
  9. Set Auth context: authenticated user + organization + roles
  10. Continue to controller
```

### 2.2 JWT Claims Structure (Expected)

```json
{
  "sub": "auth-user-uuid",
  "iss": "https://auth.example.com",
  "aud": ["scheduling-service"],
  "exp": 1711200000,
  "iat": 1711196400,
  "org_id": "org-uuid",
  "roles": ["admin"],
  "permissions": ["schedule.create", "schedule.publish", "timesheet.approve"],
  "name": "John Doe",
  "email": "john@example.com"
}
```

### 2.3 RBAC Middleware

```php
// Usage in routes:
Route::middleware(['auth.jwt', 'role:admin,manager'])->group(function () {
    Route::post('/schedules', [ScheduleController::class, 'store']);
});

Route::middleware(['auth.jwt', 'permission:schedule.publish'])->group(function () {
    Route::post('/schedules/{id}/publish', [ScheduleController::class, 'publish']);
});
```

### 2.4 Organization Scoping

All queries are automatically scoped to the authenticated user's organization via a global scope:

```php
// EnsureOrganizationScope middleware
// Applied globally — prevents cross-tenant data access
// Every model with org_id gets: ->where('org_id', auth()->user()->org_id)
```

### 2.5 Permission Definitions

| Permission | Admin | Manager | Employee |
|------------|-------|---------|----------|
| `schedule.view` | ✅ | ✅ (own locations) | ✅ (own) |
| `schedule.create` | ✅ | ✅ | ❌ |
| `schedule.publish` | ✅ | ✅ | ❌ |
| `shift.create` | ✅ | ✅ | ❌ |
| `shift.claim` | ❌ | ❌ | ✅ |
| `shift.swap` | ❌ | ❌ | ✅ (initiate) |
| `shift.swap.approve` | ✅ | ✅ | ❌ |
| `timeentry.clock` | ❌ | ✅ | ✅ |
| `timesheet.view` | ✅ | ✅ (own locations) | ✅ (own) |
| `timesheet.approve` | ✅ | ✅ | ❌ |
| `timesheet.edit` | ✅ | ✅ | ❌ |
| `leave.request` | ❌ | ❌ | ✅ |
| `leave.approve` | ✅ | ✅ | ❌ |
| `message.send` | ✅ | ✅ | ✅ |
| `group.create` | ✅ | ✅ | ❌ |
| `newsfeed.post` | ✅ | ✅ | ❌ |
| `announcement.create` | ✅ | ✅ | ❌ |
| `task.assign` | ✅ | ✅ | ❌ |
| `task.complete` | ❌ | ❌ | ✅ |
| `document.manage` | ✅ | ✅ | ✅ (own) |
| `report.view` | ✅ | ✅ | ❌ |
| `payroll.export` | ✅ | ✅ | ❌ |
| `labor.manage` | ✅ | ✅ | ❌ |
| `settings.manage` | ✅ | ❌ | ❌ |
| `location.manage` | ✅ | ❌ | ❌ |
| `geofence.manage` | ✅ | ❌ | ❌ |
| `notification.manage` | ✅ (org defaults) | ✅ (own) | ✅ (own) |

---

## 3. RESTful API Endpoint Inventory

### 3.1 Organizations & Settings

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/organization` | Get current organization details | Admin | — |
| PATCH | `/api/v1/organization` | Update organization settings | Admin | — |
| GET | `/api/v1/organization/settings` | Get org settings (overtime, breaks, etc.) | Admin | — |
| PATCH | `/api/v1/organization/settings` | Update org settings | Admin | — |

### 3.2 Locations

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations` | List all locations | Admin, Manager | FR-SCHED-017 |
| POST | `/api/v1/locations` | Create a location | Admin | FR-SCHED-017 |
| GET | `/api/v1/locations/{id}` | Get location details | Admin, Manager | FR-SCHED-017 |
| PATCH | `/api/v1/locations/{id}` | Update location | Admin | FR-SCHED-017 |
| DELETE | `/api/v1/locations/{id}` | Soft-delete location | Admin | FR-SCHED-017 |

### 3.3 Positions

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/positions` | List positions | Admin, Manager | — |
| POST | `/api/v1/positions` | Create position | Admin, Manager | — |
| GET | `/api/v1/positions/{id}` | Get position details | Admin, Manager | — |
| PATCH | `/api/v1/positions/{id}` | Update position | Admin, Manager | — |
| DELETE | `/api/v1/positions/{id}` | Soft-delete position | Admin | — |

### 3.4 Employees

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees` | List employees (filterable by location, position, status) | Admin, Manager | — |
| GET | `/api/v1/employees/{id}` | Get employee profile | Admin, Manager, Self | — |
| PATCH | `/api/v1/employees/{id}` | Update employee details | Admin, Manager | — |
| GET | `/api/v1/employees/{id}/positions` | Get employee's positions | Admin, Manager, Self | — |
| POST | `/api/v1/employees/{id}/positions` | Assign position to employee | Admin, Manager | — |
| DELETE | `/api/v1/employees/{id}/positions/{positionId}` | Remove position from employee | Admin, Manager | — |
| GET | `/api/v1/employees/{id}/locations` | Get employee's locations | Admin, Manager, Self | — |
| POST | `/api/v1/employees/{id}/locations` | Assign location to employee | Admin | — |
| DELETE | `/api/v1/employees/{id}/locations/{locationId}` | Remove location from employee | Admin | — |
| GET | `/api/v1/employees/me` | Get authenticated employee profile | Any | — |

### 3.5 Schedules & Shifts (Core Scheduling)

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/schedules` | List schedules (filter: location, week, status) | Admin, Manager | FR-SCHED-001 |
| POST | `/api/v1/schedules` | Create a schedule (draft) | Admin, Manager | FR-SCHED-001 |
| GET | `/api/v1/schedules/{id}` | Get schedule with shifts | Admin, Manager, Employee (own) | FR-SCHED-001 |
| PATCH | `/api/v1/schedules/{id}` | Update schedule metadata | Admin, Manager | FR-SCHED-001 |
| POST | `/api/v1/schedules/{id}/publish` | Publish schedule | Admin, Manager | FR-SCHED-001 |
| POST | `/api/v1/schedules/{id}/copy` | Copy schedule to another week | Admin, Manager | FR-SCHED-003 |
| GET | `/api/v1/shifts` | List shifts (filter: schedule, employee, location, date range, tag, day_part) | Admin, Manager, Employee (own) | FR-SCHED-001 |
| POST | `/api/v1/shifts` | Create a shift | Admin, Manager | FR-SCHED-001 |
| GET | `/api/v1/shifts/{id}` | Get shift details | Admin, Manager, Employee (own) | FR-SCHED-001 |
| PATCH | `/api/v1/shifts/{id}` | Update a shift (drag-drop, edit) | Admin, Manager | FR-SCHED-001 |
| DELETE | `/api/v1/shifts/{id}` | Delete a shift | Admin, Manager | FR-SCHED-001 |
| POST | `/api/v1/shifts/bulk` | Bulk create shifts (from template) | Admin, Manager | FR-SCHED-002 |
| PATCH | `/api/v1/shifts/bulk` | Bulk update shifts | Admin, Manager | FR-SCHED-001 |
| POST | `/api/v1/shifts/{id}/validate` | Validate shift for conflicts | Admin, Manager | FR-SCHED-016 |
| GET | `/api/v1/my/shifts` | Get authenticated employee's shifts | Employee | FR-SCHED-001 |
| GET | `/api/v1/my/shifts/today` | Get today's shift for employee | Employee | FR-SCHED-001 |

### 3.6 Shift Templates

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/shift-templates` | List shift templates | Admin, Manager | FR-SCHED-002 |
| POST | `/api/v1/shift-templates` | Create shift template | Admin, Manager | FR-SCHED-002 |
| GET | `/api/v1/shift-templates/{id}` | Get template details | Admin, Manager | FR-SCHED-002 |
| PATCH | `/api/v1/shift-templates/{id}` | Update template | Admin, Manager | FR-SCHED-002 |
| DELETE | `/api/v1/shift-templates/{id}` | Delete template | Admin, Manager | FR-SCHED-002 |
| POST | `/api/v1/shift-templates/{id}/apply` | Apply template to create shift(s) | Admin, Manager | FR-SCHED-002 |

### 3.7 Schedule Templates

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/schedule-templates` | List schedule templates | Admin, Manager | FR-SCHED-003 |
| POST | `/api/v1/schedule-templates` | Create schedule template (from current week) | Admin, Manager | FR-SCHED-003 |
| GET | `/api/v1/schedule-templates/{id}` | Get template details | Admin, Manager | FR-SCHED-003 |
| PATCH | `/api/v1/schedule-templates/{id}` | Update template | Admin, Manager | FR-SCHED-003 |
| DELETE | `/api/v1/schedule-templates/{id}` | Delete template | Admin, Manager | FR-SCHED-003 |
| POST | `/api/v1/schedule-templates/{id}/apply` | Apply template to a target week | Admin, Manager | FR-SCHED-003 |

### 3.8 Available Shifts

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/available-shifts` | List available/open shifts (employee sees matching only) | Any | FR-SCHED-006 |
| POST | `/api/v1/available-shifts/{id}/apply` | Employee applies for available shift | Employee | FR-SCHED-006 |
| GET | `/api/v1/available-shifts/{id}/applicants` | List applicants for available shift | Admin, Manager | FR-SCHED-006 |
| POST | `/api/v1/available-shifts/{id}/assign/{employeeId}` | Assign available shift to an applicant | Admin, Manager | FR-SCHED-006 |

### 3.9 Shift Swaps

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/shift-swaps` | List swap requests (filtered by status) | Admin, Manager, Employee (own) | FR-SCHED-009 |
| POST | `/api/v1/shift-swaps` | Initiate a swap request | Employee | FR-SCHED-009 |
| GET | `/api/v1/shift-swaps/{id}` | Get swap request details | Admin, Manager, Involved employees | FR-SCHED-009 |
| POST | `/api/v1/shift-swaps/{id}/respond` | Target employee accepts/declines | Employee (target) | FR-SCHED-009 |
| POST | `/api/v1/shift-swaps/{id}/approve` | Manager approves/denies swap | Admin, Manager | FR-SCHED-009 |

### 3.10 Unavailability

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/unavailability` | List unavailability (filter by employee, date range) | Admin, Manager, Employee (own) | FR-SCHED-010 |
| POST | `/api/v1/unavailability` | Create unavailability entry | Employee | FR-SCHED-010 |
| GET | `/api/v1/unavailability/{id}` | Get unavailability details | Admin, Manager, Employee (own) | FR-SCHED-010 |
| PATCH | `/api/v1/unavailability/{id}` | Update unavailability | Employee (own) | FR-SCHED-010 |
| DELETE | `/api/v1/unavailability/{id}` | Delete unavailability | Employee (own), Admin | FR-SCHED-010 |

### 3.11 Day Parts

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/day-parts` | List day parts | Any | FR-SCHED-011 |
| POST | `/api/v1/day-parts` | Create day part | Admin | FR-SCHED-011 |
| PATCH | `/api/v1/day-parts/{id}` | Update day part | Admin | FR-SCHED-011 |
| DELETE | `/api/v1/day-parts/{id}` | Delete day part | Admin | FR-SCHED-011 |

### 3.12 Tags

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/tags` | List tags | Any | FR-SCHED-014 |
| POST | `/api/v1/tags` | Create tag | Admin, Manager | FR-SCHED-014 |
| PATCH | `/api/v1/tags/{id}` | Update tag | Admin, Manager | FR-SCHED-014 |
| DELETE | `/api/v1/tags/{id}` | Delete tag (soft) | Admin | FR-SCHED-014 |

### 3.13 Time Entries (Clock In/Out)

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| POST | `/api/v1/time-entries/clock-in` | Clock in (mobile) | Employee | FR-TIME-001 |
| POST | `/api/v1/time-entries/clock-out` | Clock out (mobile) | Employee | FR-TIME-001 |
| POST | `/api/v1/time-entries/kiosk/clock-in` | Kiosk clock in (PIN auth) | Kiosk device | FR-TIME-002 |
| POST | `/api/v1/time-entries/kiosk/clock-out` | Kiosk clock out (PIN auth) | Kiosk device | FR-TIME-002 |
| POST | `/api/v1/time-entries/{id}/break/start` | Start break | Employee | FR-BREAK-001 |
| POST | `/api/v1/time-entries/{id}/break/end` | End break | Employee | FR-BREAK-001 |
| GET | `/api/v1/time-entries` | List time entries (filter: employee, date, location) | Admin, Manager | FR-TIME-001 |
| GET | `/api/v1/time-entries/{id}` | Get time entry details | Admin, Manager, Self | FR-TIME-001 |
| PATCH | `/api/v1/time-entries/{id}` | Edit time entry (manager correction) | Admin, Manager | FR-TIME-003 |
| GET | `/api/v1/time-entries/active` | Get current active time entry for employee | Employee | FR-TIME-001 |

### 3.14 Timesheets

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/timesheets` | List timesheets (filter: employee, pay period, location, status) | Admin, Manager | FR-TIME-003 |
| GET | `/api/v1/timesheets/{employeeId}/{payPeriod}` | Get employee timesheet for period | Admin, Manager, Self | FR-TIME-003 |
| POST | `/api/v1/timesheets/{id}/approve` | Approve timesheet | Admin, Manager | FR-TIME-005 |
| POST | `/api/v1/timesheets/bulk-approve` | Bulk approve timesheets | Admin, Manager | FR-TIME-005 |
| POST | `/api/v1/timesheets/{id}/flag` | Flag timesheet for review | Admin, Manager | FR-TIME-005 |
| GET | `/api/v1/timesheets/history` | Historical timesheet data | Admin, Manager | FR-TIME-004 |
| GET | `/api/v1/my/timesheets` | Employee's own timesheets | Employee | FR-TIME-003 |

### 3.15 Leave / Time-Off Requests

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/leave-requests` | List leave requests (filter: status, employee, date) | Admin, Manager, Employee (own) | FR-SCHED-007, FR-PTO-001 |
| POST | `/api/v1/leave-requests` | Submit a leave request | Employee | FR-SCHED-007, FR-PTO-001 |
| GET | `/api/v1/leave-requests/{id}` | Get request details | Admin, Manager, Self | FR-SCHED-007 |
| POST | `/api/v1/leave-requests/{id}/approve` | Approve leave request | Admin, Manager | FR-SCHED-007 |
| POST | `/api/v1/leave-requests/{id}/deny` | Deny leave request | Admin, Manager | FR-SCHED-007 |

### 3.16 Leave Types & PTO

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/leave-types` | List leave types | Any | FR-PTO-002 |
| POST | `/api/v1/leave-types` | Create leave type | Admin | FR-PTO-002 |
| PATCH | `/api/v1/leave-types/{id}` | Update leave type | Admin | FR-PTO-002 |
| DELETE | `/api/v1/leave-types/{id}` | Delete leave type | Admin | FR-PTO-002 |
| GET | `/api/v1/pto-balances` | List PTO balances (filter: employee) | Admin, Manager | FR-PTO-002 |
| GET | `/api/v1/pto-balances/{employeeId}` | Get employee PTO balances | Admin, Manager, Self | FR-PTO-002 |
| PATCH | `/api/v1/pto-balances/{id}` | Adjust PTO balance (admin) | Admin | FR-PTO-002 |
| GET | `/api/v1/my/pto-balances` | Employee's own PTO balances | Employee | FR-PTO-002 |

### 3.17 Conversations & Messaging

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/conversations` | List conversations for current user | Any | FR-COMM-001, FR-COMM-002 |
| POST | `/api/v1/conversations` | Create a conversation (private or group) | Any (group: Admin/Manager only) | FR-COMM-001, FR-COMM-002 |
| GET | `/api/v1/conversations/{id}` | Get conversation with recent messages | Member | FR-COMM-001 |
| PATCH | `/api/v1/conversations/{id}` | Update conversation (name, members) | Admin, Manager | FR-COMM-002 |
| GET | `/api/v1/conversations/{id}/messages` | Paginated messages in conversation | Member | FR-COMM-001 |
| POST | `/api/v1/conversations/{id}/messages` | Send a message | Member | FR-COMM-001 |
| POST | `/api/v1/conversations/{id}/read` | Mark conversation as read | Member | FR-COMM-001 |
| POST | `/api/v1/conversations/{id}/mute` | Mute/unmute conversation | Member | FR-COMM-002 |
| POST | `/api/v1/messages/bcc` | Send BCC message to multiple users | Admin, Manager | FR-COMM-005 |

### 3.18 Newsfeed

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/newsfeed-pages` | List newsfeed pages (visibility-filtered) | Any | FR-COMM-003 |
| POST | `/api/v1/newsfeed-pages` | Create newsfeed page | Admin | FR-COMM-003 |
| PATCH | `/api/v1/newsfeed-pages/{id}` | Update page (name, permissions) | Admin | FR-COMM-003, FR-COMM-006 |
| DELETE | `/api/v1/newsfeed-pages/{id}` | Delete page | Admin | FR-COMM-003 |
| GET | `/api/v1/newsfeed-pages/{id}/posts` | List posts in page | Viewer | FR-COMM-003 |
| POST | `/api/v1/newsfeed-pages/{id}/posts` | Create post | Admin, Manager (if permitted) | FR-COMM-003 |
| PATCH | `/api/v1/newsfeed-posts/{id}` | Update post | Author, Admin | FR-COMM-003 |
| DELETE | `/api/v1/newsfeed-posts/{id}` | Delete post | Author, Admin | FR-COMM-003 |
| POST | `/api/v1/newsfeed-posts/{id}/pin` | Pin/unpin post | Admin, Manager | FR-COMM-003 |
| GET | `/api/v1/newsfeed-posts/{id}/comments` | List comments | Any | FR-COMM-003 |
| POST | `/api/v1/newsfeed-posts/{id}/comments` | Add comment | Any | FR-COMM-003 |
| DELETE | `/api/v1/newsfeed-comments/{id}` | Delete comment | Author, Admin | FR-COMM-003 |

### 3.19 Announcements

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/announcements` | List active announcements | Any | FR-COMM-004 |
| POST | `/api/v1/announcements` | Create announcement | Admin, Manager | FR-COMM-004 |
| GET | `/api/v1/announcements/{id}` | Get announcement details | Any | FR-COMM-004 |
| PATCH | `/api/v1/announcements/{id}` | Update announcement | Admin, Manager | FR-COMM-004 |
| DELETE | `/api/v1/announcements/{id}` | Delete announcement | Admin | FR-COMM-004 |
| POST | `/api/v1/announcements/{id}/read` | Mark as read | Any | FR-COMM-004 |
| GET | `/api/v1/announcements/{id}/stats` | Read tracking stats | Admin, Manager | FR-COMM-004 |

### 3.20 Tasks

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/task-templates` | List task templates | Admin, Manager | FR-TASK-001 |
| POST | `/api/v1/task-templates` | Create task template | Admin, Manager | FR-TASK-001 |
| PATCH | `/api/v1/task-templates/{id}` | Update template | Admin, Manager | FR-TASK-001 |
| DELETE | `/api/v1/task-templates/{id}` | Archive template | Admin, Manager | FR-TASK-001 |
| GET | `/api/v1/tasks` | List tasks (filter: shift, employee, status) | Admin, Manager | FR-TASK-002 |
| POST | `/api/v1/tasks` | Create/assign task to shift or employee | Admin, Manager | FR-TASK-002 |
| GET | `/api/v1/tasks/{id}` | Get task with items | Any | FR-TASK-002 |
| PATCH | `/api/v1/tasks/{id}` | Update task | Admin, Manager | FR-TASK-002 |
| POST | `/api/v1/tasks/{id}/items/{itemId}/toggle` | Toggle task item completion | Employee | FR-TASK-002 |
| GET | `/api/v1/my/tasks` | Employee's tasks for today/upcoming | Employee | FR-TASK-002 |

### 3.21 Documents

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{id}/documents` | List employee documents | Admin, Manager, Self | FR-DOC-001 |
| POST | `/api/v1/employees/{id}/documents` | Upload document | Admin, Manager | FR-DOC-001 |
| GET | `/api/v1/documents/{id}` | Get document metadata | Admin, Manager, Self | FR-DOC-001 |
| GET | `/api/v1/documents/{id}/download` | Download document (signed URL) | Admin, Manager, Self | FR-DOC-001 |
| PATCH | `/api/v1/documents/{id}` | Update metadata (type, expiry) | Admin, Manager | FR-DOC-002 |
| DELETE | `/api/v1/documents/{id}` | Delete document | Admin | FR-DOC-001 |
| GET | `/api/v1/documents/expiring` | List documents expiring soon | Admin, Manager | FR-DOC-002 |

### 3.22 Geofences

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{id}/geofence` | Get geofence for location | Admin | FR-TIME-008 |
| POST | `/api/v1/locations/{id}/geofence` | Create/update geofence | Admin | FR-TIME-008 |
| DELETE | `/api/v1/locations/{id}/geofence` | Remove geofence | Admin | FR-TIME-008 |

### 3.23 Labor Costs & Budgets

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/labor-costs` | Get labor costs (filter: location, date range) | Admin, Manager | FR-LABOR-001 |
| GET | `/api/v1/labor-costs/schedule/{scheduleId}` | Labor cost for a schedule | Admin, Manager | FR-LABOR-001 |
| GET | `/api/v1/budgets` | List budgets | Admin, Manager | FR-LABOR-002 |
| POST | `/api/v1/budgets` | Create/update budget | Admin, Manager | FR-LABOR-002 |
| GET | `/api/v1/budgets/{id}` | Get budget details | Admin, Manager | FR-LABOR-002 |
| PATCH | `/api/v1/budgets/{id}` | Update budget | Admin, Manager | FR-LABOR-002 |
| DELETE | `/api/v1/budgets/{id}` | Delete budget | Admin | FR-LABOR-002 |

### 3.24 Overtime Rules, Break Rules, Holidays

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/overtime-rules` | List overtime rules | Admin | FR-LABOR-003 |
| POST | `/api/v1/overtime-rules` | Create overtime rule | Admin | FR-LABOR-003 |
| PATCH | `/api/v1/overtime-rules/{id}` | Update rule | Admin | FR-LABOR-003 |
| DELETE | `/api/v1/overtime-rules/{id}` | Delete rule | Admin | FR-LABOR-003 |
| GET | `/api/v1/break-rules` | List break rules | Admin | FR-BREAK-001 |
| POST | `/api/v1/break-rules` | Create break rule | Admin | FR-BREAK-001 |
| PATCH | `/api/v1/break-rules/{id}` | Update rule | Admin | FR-BREAK-001 |
| DELETE | `/api/v1/break-rules/{id}` | Delete rule | Admin | FR-BREAK-001 |
| GET | `/api/v1/holidays` | List holidays | Any | FR-LABOR-005 |
| POST | `/api/v1/holidays` | Create holiday | Admin | FR-LABOR-005 |
| PATCH | `/api/v1/holidays/{id}` | Update holiday | Admin | FR-LABOR-005 |
| DELETE | `/api/v1/holidays/{id}` | Delete holiday | Admin | FR-LABOR-005 |

### 3.25 Revenue

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/revenue` | Get revenue data (filter: location, date range) | Admin, Manager | FR-LABOR-008 |
| POST | `/api/v1/revenue` | Manual revenue entry | Admin, Manager | FR-LABOR-008 |
| PATCH | `/api/v1/revenue/{id}` | Update revenue entry | Admin, Manager | FR-LABOR-008 |
| DELETE | `/api/v1/revenue/{id}` | Delete revenue entry | Admin | FR-LABOR-008 |

### 3.26 Reports

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/reports/payroll` | Generate payroll report | Admin, Manager | FR-REPORT-001 |
| GET | `/api/v1/reports/labor` | Generate labor cost report | Admin, Manager | FR-REPORT-002 |
| GET | `/api/v1/reports/sales` | Generate sales/revenue report | Admin, Manager | FR-REPORT-003 |
| GET | `/api/v1/reports/attendance` | Generate attendance report | Admin, Manager | FR-REPORT-004 |
| POST | `/api/v1/reports/export` | Export report as CSV/PDF (async job) | Admin, Manager | FR-REPORT-001 |
| GET | `/api/v1/reports/exports/{id}` | Download exported report | Admin, Manager | FR-REPORT-001 |

### 3.27 Payroll Export

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| POST | `/api/v1/payroll/export` | Export timesheets for payroll (CSV/JSON) | Admin, Manager | FR-PAY-001 |
| POST | `/api/v1/payroll/sync/{provider}` | Sync with payroll provider (Gusto, Toast) | Admin | FR-PAY-001 |
| GET | `/api/v1/payroll/exports` | List export history | Admin, Manager | FR-PAY-001 |
| GET | `/api/v1/payroll/pay-periods` | Get pay period configuration | Admin | FR-PAY-002 |
| PATCH | `/api/v1/payroll/pay-periods` | Update pay period config | Admin | FR-PAY-002 |

### 3.28 Notifications

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/notifications` | List notifications for current user | Any | — |
| POST | `/api/v1/notifications/{id}/read` | Mark notification as read | Any | — |
| POST | `/api/v1/notifications/read-all` | Mark all as read | Any | — |
| GET | `/api/v1/notification-preferences` | Get user's notification preferences | Any | — |
| PATCH | `/api/v1/notification-preferences` | Update notification preferences | Any | — |
| POST | `/api/v1/devices` | Register push notification device (FCM token) | Any | — |
| DELETE | `/api/v1/devices/{token}` | Unregister device | Any | — |

### 3.29 Calendar Sync

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/calendar/feed` | Get iCal feed URL for employee | Employee | FR-SCHED-012 |
| POST | `/api/v1/calendar/feed/regenerate` | Regenerate feed URL (revoke old) | Employee | FR-SCHED-012 |
| GET | `/api/v1/calendar/ical/{token}.ics` | Public iCal feed endpoint (no auth — token in URL) | Public (token-protected) | FR-SCHED-012 |

### 3.30 Auto-Assign

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| POST | `/api/v1/schedules/{id}/auto-assign` | Generate auto-assign suggestions | Admin, Manager | FR-SCHED-013 |
| POST | `/api/v1/schedules/{id}/auto-assign/apply` | Apply auto-assign suggestions | Admin, Manager | FR-SCHED-013 |

### 3.31 Integrations

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/integrations` | List configured integrations | Admin | FR-INT-001-007 |
| POST | `/api/v1/integrations/{provider}/connect` | Connect integration (OAuth flow) | Admin | FR-INT-001-007 |
| DELETE | `/api/v1/integrations/{provider}/disconnect` | Disconnect integration | Admin | FR-INT-001-007 |
| POST | `/api/v1/integrations/{provider}/sync` | Trigger manual sync | Admin | FR-INT-001-007 |
| GET | `/api/v1/integrations/{provider}/status` | Get sync status | Admin | FR-INT-001-007 |

### 3.32 Dashboard / Summary

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/dashboard/manager` | Manager dashboard summary (today's coverage, pending approvals, alerts) | Admin, Manager | — |
| GET | `/api/v1/dashboard/employee` | Employee dashboard (today's shift, tasks, notifications) | Employee | — |

### API Conventions

- **Pagination**: `?page=1&per_page=25` (default 25, max 100)
- **Filtering**: `?filter[status]=active&filter[location_id]=uuid`
- **Sorting**: `?sort=-created_at` (prefix `-` for descending)
- **Includes**: `?include=employee,position,location` (eager load relationships)
- **Search**: `?search=term` (full-text search on applicable fields)
- **Date ranges**: `?date_from=2026-01-01&date_to=2026-01-31`

---

## 4. Database Schema Design

### 4.1 Core Tables

#### organizations
```sql
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    timezone VARCHAR(50) NOT NULL DEFAULT 'UTC',
    plan_tier VARCHAR(20) DEFAULT 'standard',
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMP NULL
);
```

#### locations
```sql
CREATE TABLE locations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(255) NOT NULL,
    address TEXT,
    lat DECIMAL(10, 8),
    lng DECIMAL(11, 8),
    timezone VARCHAR(50),
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMP NULL,
    INDEX idx_locations_org (org_id)
);
```

#### positions
```sql
CREATE TABLE positions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(255) NOT NULL,
    color VARCHAR(7) DEFAULT '#3498db',
    default_wage DECIMAL(10, 2),
    skills JSONB DEFAULT '[]',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMP NULL,
    INDEX idx_positions_org (org_id),
    UNIQUE(org_id, name)
);
```

#### employees
```sql
CREATE TABLE employees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    external_auth_id VARCHAR(255) UNIQUE NOT NULL,
    hiring_system_id VARCHAR(255),
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    avatar_url TEXT,
    pay_type VARCHAR(10) NOT NULL DEFAULT 'hourly' CHECK (pay_type IN ('hourly', 'salary')),
    hourly_wage DECIMAL(10, 2),
    annual_salary DECIMAL(12, 2),
    pin VARCHAR(10),
    role VARCHAR(20) NOT NULL DEFAULT 'employee' CHECK (role IN ('admin', 'manager', 'employee')),
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'pending')),
    hire_date DATE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMP NULL,
    INDEX idx_employees_org (org_id),
    INDEX idx_employees_auth (external_auth_id),
    INDEX idx_employees_hiring (hiring_system_id),
    INDEX idx_employees_status (org_id, status),
    UNIQUE(org_id, email)
);
```

#### employee_locations
```sql
CREATE TABLE employee_locations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    location_id UUID NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    is_primary BOOLEAN DEFAULT false,
    UNIQUE(employee_id, location_id)
);
```

#### employee_positions
```sql
CREATE TABLE employee_positions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE CASCADE,
    position_id UUID NOT NULL REFERENCES positions(id) ON DELETE CASCADE,
    wage_override DECIMAL(10, 2),
    UNIQUE(employee_id, position_id)
);
```

#### schedules
```sql
CREATE TABLE schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    location_id UUID NOT NULL REFERENCES locations(id),
    week_start_date DATE NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'published')),
    published_at TIMESTAMP,
    published_by UUID REFERENCES employees(id),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_schedules_org_loc (org_id, location_id),
    INDEX idx_schedules_week (org_id, week_start_date),
    UNIQUE(org_id, location_id, week_start_date)
);
```

#### shifts
```sql
CREATE TABLE shifts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    schedule_id UUID NOT NULL REFERENCES schedules(id) ON DELETE CASCADE,
    employee_id UUID REFERENCES employees(id),
    position_id UUID NOT NULL REFERENCES positions(id),
    location_id UUID NOT NULL REFERENCES locations(id),
    start_at TIMESTAMP NOT NULL,
    end_at TIMESTAMP NOT NULL,
    is_available BOOLEAN DEFAULT false,
    max_applicants INT,
    status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'clocked_in', 'completed', 'no_show', 'cancelled')),
    notes TEXT,
    color VARCHAR(7),
    tags JSONB DEFAULT '[]',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_shifts_schedule (schedule_id),
    INDEX idx_shifts_employee (employee_id, start_at),
    INDEX idx_shifts_location_date (location_id, start_at),
    INDEX idx_shifts_available (is_available, start_at),
    CHECK (end_at > start_at)
);
```

#### shift_applicants
```sql
CREATE TABLE shift_applicants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id UUID NOT NULL REFERENCES shifts(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id),
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    applied_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(shift_id, employee_id)
);
```

#### shift_templates
```sql
CREATE TABLE shift_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(255) NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    position_id UUID REFERENCES positions(id),
    location_id UUID REFERENCES locations(id),
    break_config JSONB DEFAULT '[]',
    tasks JSONB DEFAULT '[]',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_shift_templates_org (org_id)
);
```

#### schedule_templates
```sql
CREATE TABLE schedule_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(255) NOT NULL,
    shifts_config JSONB NOT NULL, -- Array of {day_of_week, start_time, end_time, position_id, ...}
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_schedule_templates_org (org_id)
);
```

#### shift_swap_requests
```sql
CREATE TABLE shift_swap_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    requester_shift_id UUID NOT NULL REFERENCES shifts(id),
    target_shift_id UUID NOT NULL REFERENCES shifts(id),
    requester_id UUID NOT NULL REFERENCES employees(id),
    target_id UUID NOT NULL REFERENCES employees(id),
    status VARCHAR(30) NOT NULL DEFAULT 'pending_target' 
        CHECK (status IN ('pending_target', 'pending_manager', 'approved', 'denied', 'cancelled')),
    manager_id UUID REFERENCES employees(id),
    target_responded_at TIMESTAMP,
    resolved_at TIMESTAMP,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_swaps_status (status),
    INDEX idx_swaps_requester (requester_id),
    INDEX idx_swaps_target (target_id)
);
```

#### time_entries
```sql
CREATE TABLE time_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    shift_id UUID REFERENCES shifts(id),
    location_id UUID NOT NULL REFERENCES locations(id),
    clock_in_at TIMESTAMP NOT NULL,
    clock_out_at TIMESTAMP,
    clock_in_lat DECIMAL(10, 8),
    clock_in_lng DECIMAL(11, 8),
    clock_out_lat DECIMAL(10, 8),
    clock_out_lng DECIMAL(11, 8),
    clock_in_method VARCHAR(20) DEFAULT 'mobile' CHECK (clock_in_method IN ('mobile', 'kiosk', 'manual')),
    is_auto_clock_out BOOLEAN DEFAULT false,
    total_minutes INT,
    overtime_minutes INT DEFAULT 0,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'completed', 'approved', 'flagged')),
    approved_by UUID REFERENCES employees(id),
    approved_at TIMESTAMP,
    notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_time_entries_employee (employee_id, clock_in_at),
    INDEX idx_time_entries_location (location_id, clock_in_at),
    INDEX idx_time_entries_status (status)
);
```

#### break_entries
```sql
CREATE TABLE break_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    time_entry_id UUID NOT NULL REFERENCES time_entries(id) ON DELETE CASCADE,
    break_start_at TIMESTAMP NOT NULL,
    break_end_at TIMESTAMP,
    break_type VARCHAR(10) NOT NULL CHECK (break_type IN ('meal', 'rest')),
    is_paid BOOLEAN DEFAULT false,
    duration_minutes INT,
    attestation VARCHAR(10) CHECK (attestation IN ('taken', 'missed')),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_breaks_time_entry (time_entry_id)
);
```

#### leave_types
```sql
CREATE TABLE leave_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    is_paid BOOLEAN DEFAULT true,
    color VARCHAR(7) DEFAULT '#e74c3c',
    accrual_rate DECIMAL(6, 3),
    accrual_period VARCHAR(20) CHECK (accrual_period IN ('hourly', 'per_pay_period', 'monthly', 'annually')),
    max_balance DECIMAL(8, 2),
    carryover_max DECIMAL(8, 2),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(org_id, name)
);
```

#### leave_requests
```sql
CREATE TABLE leave_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    leave_type_id UUID NOT NULL REFERENCES leave_types(id),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_hours DECIMAL(6, 2),
    notes TEXT,
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'denied', 'cancelled')),
    reviewer_id UUID REFERENCES employees(id),
    reviewed_at TIMESTAMP,
    review_notes TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_leave_employee (employee_id),
    INDEX idx_leave_dates (start_date, end_date),
    INDEX idx_leave_status (status)
);
```

#### pto_balances
```sql
CREATE TABLE pto_balances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    leave_type_id UUID NOT NULL REFERENCES leave_types(id),
    year INT NOT NULL,
    balance_hours DECIMAL(8, 2) NOT NULL DEFAULT 0,
    accrued_hours DECIMAL(8, 2) NOT NULL DEFAULT 0,
    used_hours DECIMAL(8, 2) NOT NULL DEFAULT 0,
    carried_over_hours DECIMAL(8, 2) NOT NULL DEFAULT 0,
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(employee_id, leave_type_id, year)
);
```

#### unavailability
```sql
CREATE TABLE unavailability (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    start_at TIMESTAMP NOT NULL,
    end_at TIMESTAMP NOT NULL,
    is_recurring BOOLEAN DEFAULT false,
    recurrence_rule TEXT, -- RRULE format
    notes TEXT,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_unavail_employee (employee_id, start_at)
);
```

#### conversations
```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    type VARCHAR(10) NOT NULL CHECK (type IN ('private', 'group')),
    name VARCHAR(255),
    created_by UUID NOT NULL REFERENCES employees(id),
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_conversations_org (org_id)
);
```

#### conversation_members
```sql
CREATE TABLE conversation_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id),
    is_muted BOOLEAN DEFAULT false,
    last_read_at TIMESTAMP,
    joined_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(conversation_id, employee_id)
);
```

#### messages
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_id UUID NOT NULL REFERENCES employees(id),
    body TEXT,
    type VARCHAR(10) DEFAULT 'text' CHECK (type IN ('text', 'image', 'file', 'gif')),
    media_url TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    INDEX idx_messages_conversation (conversation_id, created_at DESC)
);
```

#### newsfeed_pages, newsfeed_posts, newsfeed_comments, announcements, announcement_reads, tasks, task_items, task_templates, documents, day_parts, tags, geofences, budgets, holidays, overtime_rules, break_rules, notifications, notification_preferences, audit_logs, integration_configs, revenue

*All follow the same pattern as defined in the SRS Data Model (Section 6). Full SQL definitions follow the same conventions above with appropriate indexes, constraints, and foreign keys.*

### 4.2 Key Indexes Strategy

| Table | Index | Purpose |
|-------|-------|---------|
| shifts | `(employee_id, start_at)` | Employee schedule lookup |
| shifts | `(location_id, start_at)` | Location schedule view |
| shifts | `(schedule_id)` | Schedule-level shift listing |
| shifts | `(is_available, start_at)` | Available shifts listing |
| time_entries | `(employee_id, clock_in_at)` | Employee time history |
| time_entries | `(location_id, clock_in_at)` | Location attendance |
| messages | `(conversation_id, created_at DESC)` | Conversation message listing |
| notifications | `(recipient_id, status, created_at DESC)` | User notification inbox |
| leave_requests | `(employee_id, status)` | Employee leave history |
| audit_logs | `(org_id, entity_type, entity_id)` | Audit trail lookup |

---

## 5. NATS Integration

### 5.1 Connection Configuration

```
NATS_URL=nats://nats.internal:4222
NATS_STREAM=hiring-events
NATS_CONSUMER_GROUP=scheduling-service
NATS_DURABLE_NAME=scheduling-consumer
```

### 5.2 Subject Definitions

| Subject | Direction | Description |
|---------|-----------|-------------|
| `hiring.employee.created` | Hiring → Scheduling | New employee hired |
| `hiring.employee.updated` | Hiring → Scheduling | Employee data changed |
| `hiring.employee.deactivated` | Hiring → Scheduling | Employee terminated/deactivated |
| `hiring.employee.role_changed` | Hiring → Scheduling | Employee role/position changed |
| `hiring.employee.location_assigned` | Hiring → Scheduling | Employee assigned to location |
| `scheduling.employee.status_updated` | Scheduling → Hiring | Optional: status sync back |

### 5.3 Event Schema Example

```json
{
  "event_id": "evt_unique_uuid",
  "event_type": "hiring.employee.created",
  "version": "1.0",
  "timestamp": "2026-03-23T10:00:00Z",
  "org_id": "org_uuid",
  "payload": {
    "employee_id": "hiring_emp_uuid",
    "first_name": "Jane",
    "last_name": "Doe",
    "email": "jane@example.com",
    "phone": "+1234567890",
    "position": "Server",
    "location": "Downtown Branch",
    "hourly_rate": 15.50,
    "hire_date": "2026-03-20",
    "status": "active"
  }
}
```

### 5.4 Event Handler Pattern

```
1. Receive NATS message
2. Validate event schema version
3. Check idempotency: has event_id been processed? If yes, ACK and skip
4. Begin database transaction
5. Map hiring data → Employee entity
6. Upsert Employee (create or update based on hiring_system_id)
7. Upsert EmployeeLocation and EmployeePosition associations
8. Record event_id in processed_events table
9. Commit transaction
10. ACK NATS message
11. On failure: NACK with retry (up to 3 times with exponential backoff)
12. After 3 failures: route to dead letter queue
```

### 5.5 Dead Letter Queue

- Failed events after 3 retries sent to `scheduling.dlq`
- Admin alert triggered on DLQ message
- Manual replay tool for DLQ events
- DLQ monitoring dashboard

---

## 6. Event-Driven Architecture

### 6.1 Domain Events

| Event | Trigger | Listeners |
|-------|---------|-----------|
| `ShiftCreated` | Shift added to schedule | AutoBreakAssignment, LaborCostCalculation |
| `ShiftUpdated` | Shift modified | LaborCostRecalculation, NotifyEmployee |
| `ShiftDeleted` | Shift removed | LaborCostRecalculation, NotifyEmployee |
| `SchedulePublished` | Manager publishes schedule | NotifyAllScheduledEmployees, LockSchedule |
| `AvailableShiftPosted` | Shift marked as available | NotifyQualifiedEmployees |
| `ShiftSwapRequested` | Employee initiates swap | NotifyTargetEmployee |
| `ShiftSwapApproved` | Manager approves swap | UpdateShiftAssignments, NotifyBothEmployees |
| `EmployeeClockedIn` | Employee clocks in | UpdateShiftStatus, ValidateGeofence, LogTimeEntry |
| `EmployeeClockedOut` | Employee clocks out | CalculateHours, TriggerBreakAttestation, CheckOvertime |
| `TimesheetApproved` | Manager approves timesheet | LockTimeEntries, UpdatePayrollExportReadiness |
| `LeaveRequestSubmitted` | Employee requests leave | NotifyManager, CheckPTOBalance |
| `LeaveRequestApproved` | Manager approves leave | DeductPTO, BlockScheduling, NotifyEmployee |
| `MessageSent` | User sends message | PushNotification, IncrementUnreadCount |
| `AnnouncementCreated` | Admin creates announcement | PushNotifyTargeted, CreateReadTracking |
| `DocumentExpiring` | Document nearing expiry | NotifyManager, NotifyEmployee |
| `NoShowDetected` | Employee missed shift | NotifyManager, LogAttendance |
| `LateArrivalDetected` | Employee clocked in late | NotifyManager, LogAttendance |
| `EmployeeSyncedFromHiring` | NATS event processed | LogSync, NotifyAdmin |

### 6.2 Event Dispatching

Events dispatched via Laravel's event system using `Illuminate\Contracts\Events\Dispatcher`:

```php
// Example in ShiftService
event(new ShiftCreated($shift));

// Queued listener for async processing
class NotifySchedulePublished implements ShouldQueue
{
    public function handle(SchedulePublished $event): void
    {
        // Dispatch push notifications to all affected employees
    }
}
```

---

## 7. Caching Strategy

### 7.1 Cache Targets

| Key Pattern | Data | TTL | Invalidation |
|------------|------|-----|-------------|
| `schedule:{org}:{location}:{week}` | Published schedule with shifts | 1 hour | On shift CRUD, schedule publish |
| `employee:{id}:shifts:{week}` | Employee's shifts for a week | 30 min | On shift assignment change |
| `employee:{id}:permissions` | Employee permissions/role | 15 min | On role change |
| `org:{id}:settings` | Organization settings | 1 hour | On settings update |
| `org:{id}:locations` | Location list | 1 hour | On location CRUD |
| `org:{id}:positions` | Position list | 1 hour | On position CRUD |
| `employee:{id}:unread_count` | Unread notification count | Live (event-driven) | On new notification / read |
| `org:{id}:holidays` | Holiday list | 24 hours | On holiday CRUD |

### 7.2 Invalidation Pattern

Tag-based cache invalidation using Redis tags:

```php
Cache::tags(['org:{org_id}', 'schedules'])->flush(); // Flush all schedule caches for org
Cache::tags(['employee:{id}'])->flush(); // Flush all caches for employee
```

---

## 8. Queue & Job Processing

### 8.1 Queue Configuration

| Queue | Priority | Workers | Purpose |
|-------|----------|---------|---------|
| `notifications` | High | 4 | Push/SMS/email dispatch |
| `default` | Medium | 2 | General async jobs |
| `reports` | Low | 1 | Report generation, payroll export |
| `nats` | High | 2 | NATS event processing |
| `scheduled` | Medium | 1 | Scheduled tasks (auto clock-out, PTO accrual) |

### 8.2 Job Inventory

| Job | Queue | Trigger | Description |
|-----|-------|---------|-------------|
| `DispatchNotification` | notifications | Any system event | Multi-channel notification dispatch |
| `ProcessNATSEvent` | nats | NATS message | Employee sync from hiring |
| `GeneratePayrollReport` | reports | API request | Async report generation |
| `ExportTimesheets` | reports | API request | CSV/PDF export generation |
| `AutoClockOutJob` | scheduled | Scheduled (every 5 min) | Auto clock-out forgotten entries |
| `DetectNoShowsJob` | scheduled | Scheduled (every 5 min) | Detect and notify no-shows |
| `DetectLateArrivalsJob` | scheduled | Scheduled (every 5 min) | Detect and notify late arrivals |
| `SendShiftReminders` | scheduled | Scheduled (every 15 min) | Pre-shift reminder notifications |
| `AccruePTO` | scheduled | Scheduled (per accrual period) | Calculate and credit PTO |
| `CheckDocumentExpirations` | scheduled | Scheduled (daily) | Alert on expiring documents |
| `PublishScheduleNotify` | default | SchedulePublished event | Notify all employees of new schedule |
| `SyncPOSData` | default | Scheduled / manual | Import POS sales data |
| `CleanupExpiredAnnouncements` | scheduled | Scheduled (daily) | Deactivate expired announcements |

### 8.3 Scheduled Commands (cron)

```
* * * * *    php artisan schedule:run
```

| Command | Frequency | Description |
|---------|-----------|-------------|
| `auto-clock-out:check` | Every 5 minutes | Check for forgotten clock-ins |
| `no-show:detect` | Every 5 minutes | Detect no-shows |
| `late-arrival:detect` | Every 5 minutes | Detect late arrivals |
| `shift-reminder:send` | Every 15 minutes | Send upcoming shift reminders |
| `pto:accrue` | Per org pay period config | Run PTO accrual job |
| `documents:check-expiry` | Daily at 8:00 AM | Check for expiring documents |
| `announcements:cleanup` | Daily at midnight | Deactivate expired announcements |
| `reports:cleanup` | Weekly | Remove old exported report files |

---

## 9. Notification Service

### 9.1 Architecture

```
Event → NotificationDispatcher → Channel Router
                                    ├── PushChannel (FCM)
                                    ├── SmsChannel (Twilio/Vonage)
                                    ├── EmailChannel (SendGrid/SES)
                                    └── DatabaseChannel (in-app)
```

### 9.2 Notification Flow

```
1. Domain event fires (e.g., SchedulePublished)
2. Listener creates Notification job
3. Job checks recipient's notification preferences
4. For each enabled channel: dispatch via channel adapter
5. Record delivery status in notifications table
6. For in-app: broadcast via WebSocket for real-time
```

### 9.3 Push Notification (FCM)

- Device tokens stored per employee (multiple devices supported)
- FCM HTTP v1 API for push delivery
- Platform-specific payload formatting (iOS/Android)
- Badge count management per device
- Silent push for data-only updates

### 9.4 Template System

Each notification type has a template with variables:

```
Notification: shift_reminder
Title: "Shift Reminder: {position_name}"
Body: "Your {position_name} shift at {location_name} starts at {start_time}."
Data: { shift_id, start_at, location_name }
Deep Link: /schedule/shift/{shift_id}
```

---

## 10. File Storage

### 10.1 Storage Configuration

- **Driver**: S3-compatible (AWS S3 / MinIO / DigitalOcean Spaces)
- **Bucket Structure**: `{org_id}/documents/{employee_id}/{uuid}_{filename}`
- **Access**: Pre-signed URLs for download (temporary, 15-minute expiry)
- **Upload**: Multipart upload via API, validated server-side

### 10.2 Supported File Types

- Documents: PDF, DOCX, DOC
- Images: JPEG, PNG, WEBP
- Max file size: 25MB (configurable)

### 10.3 Security

- Files encrypted at rest (S3 SSE)
- Pre-signed URLs for all downloads (no public access)
- Virus scanning on upload (via queue job)
- Access logged in audit trail

---

## 11. API Rate Limiting & Security

### 11.1 Rate Limits

| Role | Limit | Window |
|------|-------|--------|
| Admin | 200 req | Per minute |
| Manager | 150 req | Per minute |
| Employee | 100 req | Per minute |
| API Key (3rd party) | Configurable | Per minute |
| Auth endpoints | 10 req | Per minute |
| Report generation | 5 req | Per minute |

### 11.2 Security Measures

| Measure | Implementation |
|---------|---------------|
| CORS | Configured per environment (whitelist frontend domains) |
| CSRF | Not needed for API-only (JWT auth); validate Origin header |
| Input validation | Laravel Form Requests on every endpoint |
| SQL injection | Eloquent ORM (parameterized queries) |
| XSS | JSON responses (no HTML rendering); sanitize stored text |
| Mass assignment | `$fillable` on all models |
| Rate limiting | Laravel's built-in `ThrottleRequests` middleware |
| Request size limit | 10MB for file uploads, 1MB for JSON bodies |
| HTTPS required | Enforce TLS via reverse proxy / load balancer |

---

## 12. Testing Strategy

### 12.1 Test Pyramid

| Level | Tool | Coverage Target | Focus |
|-------|------|----------------|-------|
| Unit | Pest/PHPUnit | 80%+ | Services, business rules, calculations |
| Feature (API) | Pest/PHPUnit | All endpoints | Full HTTP request/response testing |
| Integration | Pest/PHPUnit | Key flows | NATS processing, file storage, notifications |

### 12.2 Key Test Scenarios

- **Conflict Detection**: Double booking, overtime, unavailability, clopening
- **Clock In/Out**: Geofencing validation, early prevention, auto clock-out
- **Shift Swaps**: Full lifecycle (request → accept → approve)
- **Permissions**: Every endpoint validates role-based access
- **NATS Events**: Employee create/update/deactivate processing
- **Timesheet Calculations**: Regular hours, overtime, breaks, premium pay
- **PTO Accrual**: Balance calculations across pay periods

### 12.3 Testing Conventions

- Factory classes for all models (`EmployeeFactory`, `ShiftFactory`, etc.)
- Database transactions rolled back per test (using `RefreshDatabase` or transactions)
- Fake NATS, S3, FCM in tests (service mocking)
- CI pipeline runs full test suite on every PR

---

## 13. Traceability Matrix

| Domain | API Group | SRS Requirements |
|--------|-----------|-----------------|
| Scheduling | Schedules, Shifts | FR-SCHED-001, -003, -008, -016, -017 |
| Shift Templates | Shift Templates | FR-SCHED-002 |
| Schedule Templates | Schedule Templates | FR-SCHED-003 |
| Available Shifts | Available Shifts | FR-SCHED-006 |
| Shift Swaps | Shift Swaps | FR-SCHED-009 |
| Unavailability | Unavailability | FR-SCHED-010 |
| Day Parts | Day Parts | FR-SCHED-011 |
| Calendar Sync | Calendar | FR-SCHED-012 |
| Auto-Assign | Auto-Assign | FR-SCHED-013 |
| Tags | Tags | FR-SCHED-014 |
| Time Tracking | Time Entries, Clock In/Out | FR-TIME-001, -002, -006, -007, -008 |
| Timesheets | Timesheets | FR-TIME-003, -004, -005 |
| Attendance | (via scheduled jobs) | FR-TIME-009, -010, -011, -012, -013 |
| Break Management | Break Entries | FR-BREAK-001, -002, -003, -004 |
| Messaging | Conversations, Messages | FR-COMM-001, -002, -005 |
| Newsfeed | Newsfeed Pages/Posts | FR-COMM-003, -006 |
| Announcements | Announcements | FR-COMM-004 |
| Labor Costs | Labor Costs, Budgets | FR-LABOR-001, -002, -003, -004, -005, -006, -007, -008 |
| Leave/PTO | Leave Requests, PTO | FR-SCHED-007, FR-PTO-001, -002 |
| Tasks | Tasks, Templates | FR-TASK-001, -002 |
| Documents | Documents | FR-DOC-001, -002, -003 |
| Payroll | Payroll Export | FR-PAY-001, -002 |
| Reports | Reports | FR-REPORT-001, -002, -003, -004 |
| Notifications | Notifications | All NOTIF-001 through NOTIF-033 |
| Integrations | Integrations | FR-INT-001 through FR-INT-007 |
| Compliance | Break Rules, OT Rules, Holidays | FR-COMP-001, -002, -003, -004 |
| Alarms/Reminders | (via scheduled jobs + notifications) | FR-SCHED-004, -005 |

---

*End of Backend Scope Document*
*Version 1.0 — March 23, 2026*
