# Backend Scope Document
# Restaurant Shift Scheduling System — Laravel Microservice

**Version:** 3.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Plan ID:** sched-2026-004  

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

The Scheduling Microservice is a **Laravel microservice** responsible for all workforce scheduling, time tracking, communication, and labor management functionality. It:

- **Owns**: Schedules, shifts, time entries, timesheets, messaging, tasks, documents, labor data, notifications, stations, sections, certifications, tip pools, training records, side work, peak hour rules
- **Consumes**: Employee lifecycle events (Hiring System via NATS)
- **Consumes**: Authentication via **pizzasys** (central auth service) — validates Bearer tokens using AuthTokenStoreScopeMiddleware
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
│   │   ├── Models/         (Employee, EmployeeLocation, EmployeePosition, AvailabilityPreference, UniformTracking)
│   │   ├── Services/       (EmployeeService, EmployeeSyncService, TenureService)
│   │   └── Events/         (EmployeeSynced, EmployeeDeactivated)
│   ├── Organization/
│   │   ├── Models/         (Organization, Location, Position, Geofence)
│   │   └── Services/       (OrganizationService)
│   ├── ShiftType/
│   │   ├── Models/         (ShiftType, ShiftTypeCombination)
│   │   └── Services/       (ShiftTypeService)
│   ├── CrossTraining/
│   │   ├── Models/         (CrossTrainingEntry)
│   │   └── Services/       (CrossTrainingService)
│   ├── Recognition/
│   │   ├── Models/         (EmployeeRecognition)
│   │   └── Services/       (RecognitionService)
│   ├── Restaurant/
│   │   ├── Models/         (Station, Section, ShiftAssignment, PeakHourRule, TipPoolGroup, SideWorkTemplate, SideWorkAssignment, ShiftSegment)
│   │   ├── Services/       (StationService, SectionService, PeakCoverageService, TipPoolService, SideWorkService, SplitShiftService)
│   │   ├── Actions/        (AssignStation, AssignSection, ValidatePeakCoverage, AutoAssignSideWork)
│   │   ├── Events/         (StationUnstaffed, PeakCoverageInsufficient, SideWorkCompleted)
│   │   └── Policies/       (StationPolicy, SectionPolicy, TipPoolPolicy)
│   ├── Certification/
│   │   ├── Models/         (EmployeeCertification)
│   │   ├── Services/       (CertificationService)
│   │   ├── Events/         (CertificationExpiring)
│   │   └── Jobs/           (CheckExpiringCertificationsJob)
│   ├── Training/
│   │   ├── Models/         (TrainingRecord)
│   │   ├── Services/       (TrainingService)
│   │   ├── Events/         (TrainingCompleted)
│   │   └── Jobs/           (CheckTrainingProgressJob)
│   ├── Reporting/
│   │   ├── Services/       (LaborReportService, AttendanceReportService)
│   │   └── Exports/        (TimesheetExport)
│   ├── Notification/
│   │   ├── Models/         (Notification, NotificationPreference)
│   │   ├── Services/       (NotificationDispatcher)
│   │   ├── Channels/       (PushChannel, SmsChannel, EmailChannel, DatabaseChannel)
│   │   └── Notifications/  (ShiftReminderNotification, SchedulePublishedNotification, etc.)
│   └── Integration/
│       ├── NATS/           (NATSSubscriber, EventHandlers)
│       └── Calendar/       (ICalFeedGenerator)
├── Http/
│   ├── Controllers/
│   │   └── Api/V1/         (One controller per domain resource)
│   ├── Middleware/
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

### 2.1 AuthTokenStoreScopeMiddleware (API Token Validation)

Authentication is handled by **pizzasys** (central auth service). The scheduling service validates Bearer tokens by calling pizzasys's token introspection endpoint, following the **sensors-app** consumer pattern.

#### Middleware Registration

```php
// bootstrap/app.php
$middleware->alias([
    'auth.token.store' => \App\Http\Middleware\AuthTokenStoreScopeMiddleware::class,
]);
```

#### Token Validation Flow

```
1. Client sends request with Authorization: Bearer {token} header
2. AuthTokenStoreScopeMiddleware extracts the Bearer token
3. Middleware reads config/services.php auth_server block for pizzasys connection
4. Middleware calls pizzasys POST /api/v1/auth/token-verify with ServiceClient credentials:
   - Authorization: Bearer {service_call_token}
   - Body: { service, token, method, path, route_name, store_context }
5. pizzasys validates token (hash check, expiry check) and evaluates authorization rules
6. pizzasys returns: { active, roles, permissions, user, ext: { authorized } }
7. Middleware enforces: active=true AND ext.authorized=true
8. On success: exposes user_id, roles, permissions, ext to downstream controllers via request attributes
9. On failure: returns 401 (inactive/invalid token) or 403 (unauthorized)
```

#### Redis Caching

Token verification results are cached in Redis to reduce load on pizzasys:
- Cache key: SHA-256 hash of `service_name|token_hash|method|path|route_name|store_context`
- Default TTL: 30 seconds (configurable via `AUTH_SERVER_CACHE_TTL`)

#### Configuration (config/services.php)

```php
'auth_server' => [
    'base_url'     => env('AUTH_SERVER_BASE_URL', 'http://pizzasys.local'),
    'verify_path'  => env('AUTH_SERVER_VERIFY_PATH', '/api/v1/auth/token-verify'),
    'service_name' => env('AUTH_SERVER_SERVICE_NAME', 'scheduling-service'),
    'call_token'   => env('AUTH_SERVER_CALL_TOKEN', ''),
    'timeout'      => (int) env('AUTH_SERVER_TIMEOUT', 3),
    'retries'      => (int) env('AUTH_SERVER_RETRIES', 1),
    'retry_ms'     => (int) env('AUTH_SERVER_RETRY_MS', 100),
    'cache_ttl'    => (int) env('AUTH_SERVER_CACHE_TTL', 30),
],
```

#### Environment Variables

| Variable | Description | Default |
|----------|------------|--------|
| `AUTH_SERVER_BASE_URL` | pizzasys base URL | `http://pizzasys.local` |
| `AUTH_SERVER_VERIFY_PATH` | Token verify endpoint path | `/api/v1/auth/token-verify` |
| `AUTH_SERVER_SERVICE_NAME` | Service identity for pizzasys | `scheduling-service` |
| `AUTH_SERVER_CALL_TOKEN` | ServiceClient Bearer token for pizzasys | (required) |
| `AUTH_SERVER_TIMEOUT` | HTTP timeout in seconds | `3` |
| `AUTH_SERVER_RETRIES` | Retry count on failure | `1` |
| `AUTH_SERVER_RETRY_MS` | Delay between retries in ms | `100` |
| `AUTH_SERVER_CACHE_TTL` | Redis cache TTL in seconds | `30` |

### 2.2 User Management (Delegated to pizzasys)

The scheduling service does **NOT** handle user registration, password management, or email verification. These are managed entirely by **pizzasys**.

- **No registration endpoint** — users are created in pizzasys by administrators
- **No password management** — password reset/change flows are handled by pizzasys OTP system
- **No email verification** — managed by pizzasys
- **Employee records** in the scheduling service are created via NATS employee lifecycle events from the hiring system
- **Login** — clients (frontend/mobile) call pizzasys `POST /api/v1/auth/login` directly; the scheduling service never sees credentials

### 2.3 RBAC — Roles from pizzasys, Enforced Locally

Roles and permissions are managed in **pizzasys** using **Spatie Laravel Permission**. The scheduling service receives role/permission data in the token-verify response and enforces authorization locally via Laravel policies and gates. The scheduling service does **NOT** have its own Spatie Permission installation — it reads the role/permission arrays provided by pizzasys.

#### Restaurant-Specific Roles

| Role | Description | Typical Scope |
|------|-------------|---------------|
| Admin | System administrator, full access | Organization-wide |
| General Manager | Overall restaurant management | All locations assigned |
| FOH Manager | Front-of-house operations lead | Location-level FOH |
| BOH Manager | Back-of-house operations lead | Location-level BOH |
| Kitchen Manager | Kitchen operations and staffing | Location-level kitchen |
| Shift Lead | On-shift supervision | Per-shift |
| Server | FOH table service | Section-level |
| Host | FOH seating and guest flow | Location-level FOH |
| Bartender | Bar service | Station-level |
| Barback | Bar support | Station-level |
| Busser | Table clearing and reset | Section-level |
| Food Runner | Food delivery from kitchen to table | Cross FOH/BOH |
| Line Cook | Station-based cooking | Station-level |
| Prep Cook | Prep work before service | Station-level |
| Sous Chef | Kitchen second-in-command | Location-level kitchen |
| Executive Chef | Kitchen lead | Location-level kitchen |
| Dishwasher | Dish pit operations | Station-level |
| Expo | Expeditor — coordinates orders between FOH and BOH | Cross FOH/BOH |

#### Permission Groups

| Group | Permissions |
|-------|------------|
| `scheduling.*` | `scheduling.view`, `scheduling.create`, `scheduling.publish`, `scheduling.edit`, `scheduling.delete`, `scheduling.auto-assign` |
| `time-tracking.*` | `time-tracking.clock`, `time-tracking.view`, `time-tracking.edit`, `time-tracking.approve`, `time-tracking.flag` |
| `communication.*` | `communication.message`, `communication.group-create`, `communication.announce`, `communication.newsfeed-post` |
| `reports.*` | `reports.view`, `reports.export`, `reports.labor`, `reports.attendance` |
| `settings.*` | `settings.organization`, `settings.locations`, `settings.roles`, `settings.integrations` |
| `stations.*` | `stations.view`, `stations.manage`, `stations.assign` |
| `sections.*` | `sections.view`, `sections.manage`, `sections.assign` |
| `certifications.*` | `certifications.view`, `certifications.manage`, `certifications.verify` |
| `training.*` | `training.view`, `training.manage`, `training.assign` |
| `cross-training.*` | `cross-training.view`, `cross-training.manage` |
| `recognition.*` | `recognition.view`, `recognition.create` |

```php
// Usage in routes (Spatie middleware):
Route::middleware(['auth.token.store', 'role:Admin|General Manager|FOH Manager'])->group(function () {
    Route::post('/schedules', [ScheduleController::class, 'store']);
});

Route::middleware(['auth.token.store', 'permission:scheduling.publish'])->group(function () {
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

### 2.5 Permission Matrix (Abridged)

| Permission | Admin | General Manager | FOH/BOH/Kitchen Manager | Shift Lead | Server/Cook/etc. |
|------------|-------|----------------|------------------------|------------|-----------------|
| `scheduling.view` | ✅ | ✅ | ✅ (own locations) | ✅ (own shifts) | ✅ (own) |
| `scheduling.create` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `scheduling.publish` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `time-tracking.clock` | ❌ | ✅ | ✅ | ✅ | ✅ |
| `time-tracking.approve` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `stations.manage` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `stations.assign` | ✅ | ✅ | ✅ | ✅ | ❌ |
| `sections.manage` | ✅ | ✅ | ✅ (FOH only) | ❌ | ❌ |
| `sections.assign` | ✅ | ✅ | ✅ (FOH only) | ✅ | ❌ |
| `certifications.manage` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `certifications.verify` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `training.manage` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `training.assign` | ✅ | ✅ | ✅ | ✅ | ❌ |
| `communication.announce` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `reports.view` | ✅ | ✅ | ✅ | ❌ | ❌ |
| `settings.organization` | ✅ | ❌ | ❌ | ❌ | ❌ |

### 2.6 Service-to-Service Authentication

The scheduling service authenticates with pizzasys for token verification using a **ServiceClient** identity:

- **ServiceClient registration**: scheduling is registered as a service client in pizzasys with a unique name (`scheduling-service`)
- **Token format**: `base64(random_bytes(48))` — stored as SHA-256 hash in pizzasys, plaintext in scheduling's `.env` (`AUTH_SERVER_CALL_TOKEN`)
- **Token rotation**: rotate via pizzasys admin API; update scheduling's environment variable
- **Authentication flow**: scheduling sends its ServiceClient token as `Authorization: Bearer {call_token}` when calling `/api/v1/auth/token-verify`
- pizzasys validates the service caller via `ServiceCallerAuthenticator` (checks Bearer token hash + service name + is_active + expiry)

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
| GET | `/api/v1/reports/attendance` | Generate attendance report | Admin, Manager | FR-REPORT-004 |
| POST | `/api/v1/reports/export` | Export report as CSV/PDF (async job) | Admin, Manager | FR-REPORT-001 |
| GET | `/api/v1/reports/exports/{id}` | Download exported report | Admin, Manager | FR-REPORT-001 |

### 3.27 Payroll Integration (Future Phase)

> **Note:** Payroll integration will be handled via a third-party API in a future phase. The system will expose approved timesheet data through standard API endpoints. No payroll-specific export or sync endpoints are included in this version.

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

### 3.33 Authentication Endpoints

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| POST | `/api/v1/auth/register` | Register a new user account | Public | FR-AUTH-001 |
| POST | `/api/v1/auth/login` | Login with email/password | Public | FR-AUTH-001 |
| POST | `/api/v1/auth/logout` | Logout (invalidate session/token) | Authenticated | FR-AUTH-001 |
| POST | `/api/v1/auth/forgot-password` | Request password reset email | Public | FR-AUTH-002 |
| POST | `/api/v1/auth/reset-password` | Reset password with token | Public | FR-AUTH-002 |
| POST | `/api/v1/auth/verify-email` | Verify email address | Public (signed URL) | FR-AUTH-003 |
| GET | `/api/v1/auth/user` | Get authenticated user profile | Authenticated | FR-AUTH-001 |
| PUT | `/api/v1/auth/user` | Update authenticated user profile | Authenticated | FR-AUTH-001 |
| POST | `/api/v1/auth/tokens` | Create API token (for mobile clients) | Authenticated | FR-AUTH-004 |
| DELETE | `/api/v1/auth/tokens/{token}` | Revoke a specific API token | Authenticated | FR-AUTH-004 |

### 3.34 Stations Management

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{location}/stations` | List stations for a location | Any (authenticated) | FR-REST-001 |
| POST | `/api/v1/locations/{location}/stations` | Create a station | Admin, General Manager, BOH/Kitchen Manager | FR-REST-001 |
| GET | `/api/v1/stations/{station}` | Get station details | Any (authenticated) | FR-REST-001 |
| PUT | `/api/v1/stations/{station}` | Update a station | Admin, General Manager, BOH/Kitchen Manager | FR-REST-001 |
| DELETE | `/api/v1/stations/{station}` | Delete a station | Admin, General Manager | FR-REST-001 |
| POST | `/api/v1/stations/{station}/assign` | Assign employee to station for a shift | Admin, Manager, Shift Lead | FR-REST-002 |

### 3.35 Sections Management (FOH)

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{location}/sections` | List sections for a location | Any (authenticated) | FR-REST-003 |
| POST | `/api/v1/locations/{location}/sections` | Create a section | Admin, General Manager, FOH Manager | FR-REST-003 |
| GET | `/api/v1/sections/{section}` | Get section details | Any (authenticated) | FR-REST-003 |
| PUT | `/api/v1/sections/{section}` | Update a section | Admin, General Manager, FOH Manager | FR-REST-003 |
| DELETE | `/api/v1/sections/{section}` | Delete a section | Admin, General Manager | FR-REST-003 |
| POST | `/api/v1/sections/{section}/assign` | Assign server to section for a shift | Admin, Manager, Shift Lead | FR-REST-004 |
| GET | `/api/v1/sections/{section}/tables` | Get table layout for section | Any (authenticated) | FR-REST-003 |

### 3.36 Food Safety Certifications

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{employee}/certifications` | List employee certifications | Admin, Manager, Self | FR-REST-005 |
| POST | `/api/v1/employees/{employee}/certifications` | Add a certification record | Admin, Manager | FR-REST-005 |
| PUT | `/api/v1/certifications/{certification}` | Update a certification | Admin, Manager | FR-REST-005 |
| DELETE | `/api/v1/certifications/{certification}` | Delete a certification | Admin, Manager | FR-REST-005 |
| GET | `/api/v1/certifications/expiring` | All certifications expiring soon (org-wide) | Admin, Manager | FR-REST-006 |
| GET | `/api/v1/certifications/expired` | All expired certifications (org-wide) | Admin, Manager | FR-REST-006 |
| POST | `/api/v1/certifications/{certification}/verify` | Manager verifies a certification | Admin, Manager | FR-REST-007 |

### 3.37 Side Work

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{location}/side-work-templates` | List side work templates for a location | Admin, Manager, Shift Lead | FR-REST-008 |
| POST | `/api/v1/locations/{location}/side-work-templates` | Create a side work template | Admin, Manager | FR-REST-008 |
| PUT | `/api/v1/side-work-templates/{template}` | Update a side work template | Admin, Manager | FR-REST-008 |
| DELETE | `/api/v1/side-work-templates/{template}` | Delete a side work template | Admin, Manager | FR-REST-008 |
| GET | `/api/v1/shifts/{shift}/side-work` | Get side work for a specific shift | Any (authenticated) | FR-REST-009 |
| POST | `/api/v1/shifts/{shift}/side-work/complete` | Mark side work task complete | Employee (assigned) | FR-REST-009 |

### 3.38 Peak Hour Rules

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{location}/peak-rules` | List peak hour rules for a location | Admin, Manager | FR-REST-010 |
| POST | `/api/v1/locations/{location}/peak-rules` | Create a peak hour rule | Admin, Manager | FR-REST-010 |
| PUT | `/api/v1/peak-rules/{rule}` | Update a peak hour rule | Admin, Manager | FR-REST-010 |
| DELETE | `/api/v1/peak-rules/{rule}` | Delete a peak hour rule | Admin, Manager | FR-REST-010 |
| GET | `/api/v1/locations/{location}/peak-rules/coverage-check` | Validate schedule coverage against peak rules | Admin, Manager | FR-REST-011 |

### 3.39 Tip Pool Configuration

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/locations/{location}/tip-pools` | List tip pool groups for a location | Admin, Manager | FR-REST-012 |
| POST | `/api/v1/locations/{location}/tip-pools` | Create a tip pool group | Admin, Manager | FR-REST-012 |
| PUT | `/api/v1/tip-pools/{pool}` | Update a tip pool group | Admin, Manager | FR-REST-012 |
| DELETE | `/api/v1/tip-pools/{pool}` | Delete a tip pool group | Admin, Manager | FR-REST-012 |
| GET | `/api/v1/tip-pools/{pool}/shifts` | List shifts belonging to this tip pool | Admin, Manager | FR-REST-012 |

### 3.40 Training & Onboarding

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{employee}/training` | List training records for employee | Admin, Manager, Self | FR-REST-013 |
| POST | `/api/v1/employees/{employee}/training` | Create a training record | Admin, Manager | FR-REST-013 |
| PUT | `/api/v1/training/{record}` | Update a training record | Admin, Manager | FR-REST-013 |
| GET | `/api/v1/training/in-progress` | All active training across org | Admin, Manager | FR-REST-014 |
| POST | `/api/v1/shifts/{shift}/mark-training` | Mark a shift as a training shift | Admin, Manager | FR-REST-014 |

### 3.41 Split Shifts

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| POST | `/api/v1/shifts/split` | Create a split shift (multi-segment) | Admin, Manager | FR-REST-015 |
| GET | `/api/v1/shifts/{shift}/segments` | Get segments of a split shift | Any (authenticated) | FR-REST-015 |

### 3.42 Shift Types

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/shift-types` | List shift types for org | Admin, Manager | FR-EXCEL-001 |
| POST | `/api/v1/shift-types` | Create a shift type | Admin | FR-EXCEL-001 |
| PATCH | `/api/v1/shift-types/{id}` | Update a shift type | Admin | FR-EXCEL-001 |
| DELETE | `/api/v1/shift-types/{id}` | Delete a shift type | Admin | FR-EXCEL-001 |

### 3.43 Cross-Training

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/cross-training` | Get cross-training matrix (filterable by location, station, employee) | Admin, Manager | FR-EXCEL-009 |
| POST | `/api/v1/cross-training` | Add cross-training entry | Admin, Manager | FR-EXCEL-009 |
| PATCH | `/api/v1/cross-training/{id}` | Update proficiency level | Admin, Manager | FR-EXCEL-009 |
| DELETE | `/api/v1/cross-training/{id}` | Remove cross-training entry | Admin, Manager | FR-EXCEL-009 |
| GET | `/api/v1/employees/{id}/cross-training` | Get employee's cross-training profile | Admin, Manager, Self | FR-EXCEL-009 |

### 3.44 Employee Recognition

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{id}/recognitions` | List recognitions for employee | Admin, Manager, Self | FR-EXCEL-017 |
| POST | `/api/v1/employees/{id}/recognitions` | Create recognition entry | Admin, Manager, Shift Lead | FR-EXCEL-017 |
| GET | `/api/v1/recognitions` | List all recognitions (filter: type, date, employee) | Admin, Manager | FR-EXCEL-017 |

### 3.45 Availability Preferences

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{id}/availability-preference` | Get employee's availability preference | Admin, Manager, Self | FR-EXCEL-005 |
| PUT | `/api/v1/employees/{id}/availability-preference` | Set/update availability preference | Admin, Manager, Self | FR-EXCEL-005 |

### 3.46 Employee Extensions

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/employees/{id}/tenure` | Get tenure info + milestones | Admin, Manager, Self | FR-EXCEL-008 |
| GET | `/api/v1/employees/{id}/safety-score` | Get safety score history | Admin, Manager, Self | FR-EXCEL-007 |
| PATCH | `/api/v1/employees/{id}/safety-score` | Update safety score | Admin, Manager | FR-EXCEL-007 |
| GET | `/api/v1/employees/{id}/uniform` | Get uniform tracking info | Admin, Manager, Self | FR-EXCEL-006 |
| PATCH | `/api/v1/employees/{id}/uniform` | Update uniform tracking | Admin, Manager | FR-EXCEL-006 |

### 3.47 Schedule Export

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| GET | `/api/v1/schedules/{id}/print` | Get printable schedule (HTML or PDF) | Admin, Manager | FR-EXCEL-019 |
| GET | `/api/v1/schedules/{id}/coverage-chart` | Get position coverage timeline data | Admin, Manager | FR-EXCEL-020 |

### 3.48 Attendance Extensions

| Method | URI | Description | Auth | SRS Ref |
|--------|-----|-------------|------|---------|
| PATCH | `/api/v1/attendance/{id}/classify` | Classify absence as excused/unexcused | Admin, Manager | FR-EXCEL-016 |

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
    operating_hours JSONB DEFAULT '{}',
    week_start_day VARCHAR(3) DEFAULT 'mon' CHECK (week_start_day IN ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun')),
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
    base_pay_rate DECIMAL(8,2),
    performance_pay_rate DECIMAL(8,2),
    max_weekly_hours INT,
    hierarchy_level INT,
    hierarchy_code VARCHAR(10),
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
    hiring_system_id VARCHAR(255),
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    password VARCHAR(255) NOT NULL,
    email_verified_at TIMESTAMP,
    phone VARCHAR(20),
    avatar_url TEXT,
    pay_type VARCHAR(10) NOT NULL DEFAULT 'hourly' CHECK (pay_type IN ('hourly', 'salary')),
    hourly_wage DECIMAL(10, 2),
    annual_salary DECIMAL(12, 2),
    pin VARCHAR(10),
    role VARCHAR(20) NOT NULL DEFAULT 'employee' CHECK (role IN ('admin', 'manager', 'employee')),
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'pending')),
    hire_date DATE,
    safety_score DECIMAL(3,1),
    tax_classification VARCHAR(10) DEFAULT 'W2' CHECK (tax_classification IN ('W2', '1099')),
    employment_type VARCHAR(5) DEFAULT 'FT' CHECK (employment_type IN ('FT', 'PT')),
    desired_weekly_hours INT,
    date_of_birth DATE,
    family_status VARCHAR(50),
    has_vehicle BOOLEAN DEFAULT false,
    is_new_team_member BOOLEAN DEFAULT false,
    new_member_since DATE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMP NULL,
    INDEX idx_employees_org (org_id),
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
    shift_type_id UUID REFERENCES shift_types(id),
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
    is_voluntary BOOLEAN DEFAULT false,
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
    absence_type VARCHAR(20) CHECK (absence_type IN ('excused', 'unexcused')),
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

### 4.2 Restaurant-Specific Tables

#### stations
```sql
CREATE TABLE stations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id UUID NOT NULL REFERENCES locations(id),
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL CHECK (type IN ('foh', 'boh')),
    description TEXT,
    display_order INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(location_id, name)
);
```

#### sections
```sql
CREATE TABLE sections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id UUID NOT NULL REFERENCES locations(id),
    name VARCHAR(100) NOT NULL,
    table_count INTEGER DEFAULT 0,
    seat_capacity INTEGER DEFAULT 0,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(location_id, name)
);
```

#### shift_assignments
```sql
CREATE TABLE shift_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id UUID NOT NULL REFERENCES shifts(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id),
    station_id UUID REFERENCES stations(id),
    section_id UUID REFERENCES sections(id),
    assigned_at TIMESTAMP DEFAULT NOW(),
    assigned_by UUID REFERENCES employees(id),
    CHECK (station_id IS NOT NULL OR section_id IS NOT NULL)
);
```

#### employee_certifications
```sql
CREATE TABLE employee_certifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    certification_type VARCHAR(50) NOT NULL,
    certification_name VARCHAR(200) NOT NULL,
    issued_date DATE NOT NULL,
    expiry_date DATE,
    document_url VARCHAR(500),
    verified_by UUID REFERENCES employees(id),
    verified_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'expired', 'revoked')),
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### side_work_templates
```sql
CREATE TABLE side_work_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id UUID NOT NULL REFERENCES locations(id),
    role VARCHAR(50) NOT NULL,
    shift_type VARCHAR(20) NOT NULL CHECK (shift_type IN ('opening', 'mid', 'closing')),
    tasks JSONB NOT NULL DEFAULT '[]',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### side_work_assignments
```sql
CREATE TABLE side_work_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id UUID NOT NULL REFERENCES shifts(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id),
    template_id UUID REFERENCES side_work_templates(id),
    tasks_snapshot JSONB NOT NULL,
    completed_tasks JSONB DEFAULT '[]',
    completed_at TIMESTAMP,
    verified_by UUID REFERENCES employees(id),
    created_at TIMESTAMP DEFAULT NOW()
);
```

#### tip_pool_groups
```sql
CREATE TABLE tip_pool_groups (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id UUID NOT NULL REFERENCES locations(id),
    name VARCHAR(100) NOT NULL,
    eligible_positions JSONB NOT NULL DEFAULT '[]',
    distribution_method VARCHAR(30) DEFAULT 'equal' CHECK (distribution_method IN ('equal', 'hours_based', 'points_based')),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### peak_hour_rules
```sql
CREATE TABLE peak_hour_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    location_id UUID NOT NULL REFERENCES locations(id),
    day_of_week SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    min_foh_staff INTEGER DEFAULT 0,
    min_boh_staff INTEGER DEFAULT 0,
    min_per_station JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### training_records
```sql
CREATE TABLE training_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    position VARCHAR(50) NOT NULL,
    station_id UUID REFERENCES stations(id),
    trainer_id UUID REFERENCES employees(id),
    shift_id UUID REFERENCES shifts(id),
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP,
    status VARCHAR(20) DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'failed', 'cancelled')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

#### shift_segments
```sql
CREATE TABLE shift_segments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    shift_id UUID NOT NULL REFERENCES shifts(id) ON DELETE CASCADE,
    segment_number SMALLINT NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    is_paid BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    CHECK (end_time > start_time)
);
```

### 4.3 Excel-Derived Feature Tables

#### shift_types
```sql
CREATE TABLE shift_types (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    code VARCHAR(10) NOT NULL,
    time_range_start TIME NOT NULL,
    time_range_end TIME NOT NULL,
    display_order INT DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_shift_types_org (org_id),
    UNIQUE(org_id, code)
);
-- FR-EXCEL-001: Named shift types (X1/X2/X3/X4) with defined time ranges
```

#### shift_type_combinations
```sql
CREATE TABLE shift_type_combinations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL REFERENCES organizations(id),
    name VARCHAR(100) NOT NULL,
    code VARCHAR(20) NOT NULL,
    shift_type_ids JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(org_id, code)
);
-- FR-EXCEL-001: Combination shift types (X1/2, X2/3, etc.)
```

#### cross_training_entries
```sql
CREATE TABLE cross_training_entries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    station_id UUID NOT NULL REFERENCES stations(id),
    proficiency_level INT NOT NULL CHECK (proficiency_level BETWEEN 1 AND 5),
    certified_at TIMESTAMP,
    certified_by UUID REFERENCES employees(id),
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_cross_training_employee (employee_id),
    INDEX idx_cross_training_station (station_id),
    UNIQUE(employee_id, station_id)
);
-- FR-EXCEL-009: Cross-training matrix with proficiency scoring per station
```

#### employee_recognitions
```sql
CREATE TABLE employee_recognitions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    type VARCHAR(5) NOT NULL CHECK (type IN ('O', 'P', 'A', 'G', 'SA', 'W', 'CDV')),
    issued_by UUID REFERENCES employees(id),
    issued_at TIMESTAMP NOT NULL DEFAULT NOW(),
    notes TEXT,
    related_shift_id UUID REFERENCES shifts(id),
    created_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_recognitions_employee (employee_id),
    INDEX idx_recognitions_type (type)
);
-- FR-EXCEL-017: Employee recognition tracking (Outstanding, Positive, etc.)
```

#### availability_preferences
```sql
CREATE TABLE availability_preferences (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    preference_code VARCHAR(5) NOT NULL CHECK (preference_code IN ('OA', 'AM', 'PM', 'SS')),
    notes TEXT,
    effective_from DATE NOT NULL,
    effective_to DATE,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    INDEX idx_avail_pref_employee (employee_id),
    INDEX idx_avail_pref_dates (effective_from, effective_to)
);
-- FR-EXCEL-005: Structured availability preference codes
```

#### uniform_tracking
```sql
CREATE TABLE uniform_tracking (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id UUID NOT NULL REFERENCES employees(id),
    issued BOOLEAN DEFAULT false,
    shirt_count INT DEFAULT 0,
    issued_at DATE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(employee_id)
);
-- FR-EXCEL-006: Uniform issuance and tracking per employee
```

### 4.4 Key Indexes Strategy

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
| stations | `(location_id, is_active)` | Active stations per location |
| sections | `(location_id, is_active)` | Active sections per location |
| shift_assignments | `(shift_id, employee_id)` | Assignment lookup per shift |
| employee_certifications | `(employee_id, status)` | Employee certification status |
| employee_certifications | `(expiry_date, status)` | Expiring certification alerts |
| peak_hour_rules | `(location_id, day_of_week)` | Peak rules per location/day |
| training_records | `(employee_id, status)` | Active training per employee |
| side_work_assignments | `(shift_id, employee_id)` | Side work per shift |
| shift_segments | `(shift_id, segment_number)` | Split shift segment ordering |
| shift_types | `(org_id, is_active)` | Active shift types per org |
| cross_training_entries | `(employee_id, station_id)` | Cross-training lookup |
| cross_training_entries | `(station_id, proficiency_level)` | Station coverage by proficiency |
| employee_recognitions | `(employee_id, issued_at)` | Recognition history per employee |
| availability_preferences | `(employee_id, effective_from)` | Active preference lookup |
| uniform_tracking | `(employee_id)` | Uniform status per employee |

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
| `CertificationExpiring` | Certification within 30/60/90 days of expiry | NotifyEmployee, NotifyManager |
| `PeakCoverageInsufficient` | Published schedule has insufficient peak coverage | AlertSchedulingManagers |
| `SideWorkCompleted` | Employee marks all side work tasks complete | TriggerVerificationRequest (Shift Lead) |
| `TrainingCompleted` | Training record marked complete | UnlockPosition, NotifyManager, NotifyEmployee |
| `StationUnstaffed` | Published schedule has unstaffed station during operating hours | AlertSchedulingManagers |
| `CrossTrainingUpdated` | Cross-training entry added/changed | InvalidateCrossTrainingCache |
| `RecognitionAwarded` | Employee recognition created | NotifyEmployee, LogRecognition |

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
| `location:{id}:stations` | Station list for location | 1 hour | On station CRUD |
| `location:{id}:sections` | Section list for location | 1 hour | On section CRUD |
| `location:{id}:peak_rules` | Peak hour rules for location | 1 hour | On peak rule CRUD |
| `location:{id}:tip_pools` | Tip pool groups for location | 1 hour | On tip pool CRUD |
| `org:{id}:shift_types` | Shift type list for org | 1 hour | On shift type CRUD |
| `location:{id}:cross_training` | Cross-training matrix for location | 30 min | On cross-training entry CRUD |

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
| `CheckExpiringCertifications` | scheduled | Scheduled (daily) | Alert on expiring certifications (30/60/90 day) |
| `ValidatePeakCoverage` | scheduled | Scheduled (daily) | Validate next 7 days peak hour staffing |
| `AutoAssignSideWork` | default | Schedule published | Auto-assign side work when shifts published |
| `CheckTrainingProgress` | scheduled | Scheduled (weekly) | Check training progress and send reminders |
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
| `certification:check-expiring` | Daily at 8:00 AM | Check for expiring certifications (30/60/90 day alerts) |
| `peak-coverage:validate` | Daily at 6:00 AM | Validate next 7 days' peak hour coverage |
| `side-work:auto-assign` | On schedule publish | Auto-assign side work when shifts are published |
| `training:check-progress` | Weekly (Monday 9 AM) | Check training progress and send reminders |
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
| CSRF | Not applicable — all API auth uses Bearer tokens validated via AuthTokenStoreScopeMiddleware; no cookie-based auth |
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
| Reports | Reports | FR-REPORT-001, -002, -003, -004 |
| Notifications | Notifications | All NOTIF-001 through NOTIF-033 |
| Integrations | Integrations | FR-INT-001 through FR-INT-007 |
| Compliance | Break Rules, OT Rules, Holidays | FR-COMP-001, -002, -003, -004 |
| Alarms/Reminders | (via scheduled jobs + notifications) | FR-SCHED-004, -005 |
| Authentication | Auth Endpoints | FR-AUTH-001, -002, -003, -004 |
| Stations | Stations Management | FR-REST-001, -002 |
| Sections (FOH) | Sections Management | FR-REST-003, -004 |
| Certifications | Food Safety Certifications | FR-REST-005, -006, -007 |
| Side Work | Side Work Templates & Assignments | FR-REST-008, -009 |
| Peak Hour Rules | Peak Hour Rules & Coverage | FR-REST-010, -011 |
| Tip Pools | Tip Pool Configuration | FR-REST-012 |
| Training | Training & Onboarding | FR-REST-013, -014 |
| Split Shifts | Split Shift Segments | FR-REST-015 |
| Shift Types | Shift Types CRUD | FR-EXCEL-001 |
| Cross-Training | Cross-Training Matrix | FR-EXCEL-009 |
| Availability Preferences | Availability Preference | FR-EXCEL-005 |
| Uniform Tracking | Employee Uniform | FR-EXCEL-006 |
| Safety Scores | Employee Safety Score | FR-EXCEL-007 |
| Tenure | Employee Tenure & Milestones | FR-EXCEL-008 |
| Voluntary Overtime | Time Entry Extensions | FR-EXCEL-013 |
| Employee Classification | Employee Extensions (FT/PT, W2/1099) | FR-EXCEL-004, FR-EXCEL-014 |
| Absence Classification | Attendance Extensions | FR-EXCEL-016 |
| Recognition | Employee Recognition | FR-EXCEL-017 |
| Schedule Export | Printable Schedule, Coverage Chart | FR-EXCEL-019, FR-EXCEL-020 |
| Dual-Rate Pay | Position Pay Rates | FR-EXCEL-002, FR-EXCEL-003 |
| Position Hierarchy | Position Hierarchy Levels | FR-EXCEL-002 |
| Operating Hours | Location Extensions | FR-EXCEL-011, FR-EXCEL-015 |
| Payroll | (Future phase — third-party API) | Deferred |

---

*End of Backend Scope Document*
*Version 3.0 — March 23, 2026*
