# Software Requirements Specification (SRS)
# Restaurant Shift Scheduling System

**Version:** 1.0  
**Date:** March 23, 2026  
**Status:** Draft  
**Plan ID:** sched-2026-001  

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [System Overview & Architecture](#2-system-overview--architecture)
3. [Stakeholders & User Roles](#3-stakeholders--user-roles)
4. [Functional Requirements](#4-functional-requirements)
   - 4.1 Scheduling
   - 4.2 Time Tracking & Attendance
   - 4.3 Employee Breaks
   - 4.4 Communication
   - 4.5 Labor Cost Management
   - 4.6 Reporting & Analytics
   - 4.7 PTO & Leave Management
   - 4.8 Task Management
   - 4.9 Employee Document Management
   - 4.10 Payroll Integration (Future Phase)
   - 4.11 Mobile Application
   - 4.12 Integrations
   - 4.13 Labor Compliance
   - 4.14 Advanced / AI Features (Competitor-Inspired)
   - 4.15 Restaurant Operations
   - 4.16 Excel-Derived Operational Features
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [Data Model Overview](#6-data-model-overview)
7. [Integration Requirements](#7-integration-requirements)
8. [Notification System Requirements](#8-notification-system-requirements)
9. [Automation & Business Rules](#9-automation--business-rules)
10. [Assumptions & Constraints](#10-assumptions--constraints)
11. [Appendices](#11-appendices)

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines the complete functional and non-functional requirements for a Restaurant Shift Scheduling System, purpose-built for restaurant operations including front-of-house (FOH) and back-of-house (BOH) workforce management. The system is inspired by leading platforms including 7shifts, HotSchedules/Fourth, Homebase, and Restaurant365, and aims to provide a comprehensive restaurant workforce management solution.

This document serves as the **single source of truth** for all development teams (backend, frontend, mobile) and will be referenced by all scope documents.

### 1.2 Scope

The system encompasses:

- **Employee Scheduling** — Shift creation, template management, conflict detection, multi-location scheduling
- **Time Tracking & Attendance** — Mobile/kiosk time clock, geofencing, timesheets, attendance reporting
- **Employee Break Management** — Break scheduling, automation, compliance tracking
- **Team Communication** — Private/group messaging, newsfeed, announcements
- **Labor Cost Management** — Wage tracking, budgeting, overtime, labor vs. revenue analysis
- **Reporting & Analytics** — Labor cost, attendance, and operational reports
- **PTO & Leave Management** — Time-off requests, PTO balances, leave type management
- **Task Management** — Shift task assignment, checklists, templates
- **Employee Document Management** — Document storage, expiration tracking, permissions
- **Restaurant Operations** — Station & section management, side work, food safety certifications, peak hour staffing, tip pool tracking, split shifts, training shifts, seasonal staffing
- **Labor Compliance** — Break law, overtime, certification tracking, fair workweek

The system is designed as a **microservice** that integrates into an existing ecosystem:
- Delegates authentication to **pizzasys** (central auth service) — the scheduling service validates Bearer tokens via AuthTokenStoreScopeMiddleware following the sensors-app consumer pattern
- Syncs employee data from a **Hiring System** via **NATS messaging**
- Exposes a **RESTful API** consumed by a Next.js frontend and Flutter mobile app

### 1.3 Definitions & Acronyms

| Term | Definition |
|------|-----------|
| **Shift** | A scheduled work period with a start time, end time, position, and location |
| **Schedule** | A collection of shifts for a defined time period (typically a week) |
| **Template** | A reusable shift or schedule configuration |
| **Day Part** | A named segment of the day (e.g., morning, afternoon, evening) |
| **Clopening** | A close-then-open shift pattern (closing one day, opening the next) giving insufficient rest |
| **Geofence** | A GPS-defined perimeter around a work location for clock-in verification |
| **PTO** | Paid Time Off |
| **NATS** | A cloud-native messaging system used for inter-service communication |
| **JWT** | JSON Web Token — Sanctum personal access tokens issued by pizzasys; validated by the scheduling service via token introspection |
| **pizzasys** | Central authentication and authorization service (RnD-Experts-Team/pizzasys) managing users, roles, permissions, and Sanctum tokens |
| **AuthTokenStoreScopeMiddleware** | Middleware pattern (from sensors-app) that validates Bearer tokens against pizzasys /api/v1/auth/token-verify |
| **Token Introspection** | Process of verifying a token's validity and authorization by calling pizzasys POST /api/v1/auth/token-verify |
| **ServiceClient** | A registered service identity in pizzasys used for service-to-service authentication (hashed tokens) |
| **RBAC** | Role-Based Access Control |
| **MVP** | Minimum Viable Product — first release priority |
| **P2** | Phase 2 — second release priority |
| **P3** | Phase 3 — third release priority |
| **SLA** | Service Level Agreement |
| **WCAG** | Web Content Accessibility Guidelines |
| **FOH** | Front of House — customer-facing areas (dining room, bar, host stand) |
| **BOH** | Back of House — kitchen, prep areas, dishwashing, storage |
| **Station** | A specific work area within BOH (grill, sauté, salad, etc.) |
| **Section** | A group of tables assigned to a server in FOH |
| **Side Work** | Pre/post-shift tasks (rolling silverware, restocking, cleaning) |
| **Cover** | One guest served; used for labor forecasting |
| **Turn** | Complete table cycle (seat → serve → clear → reset) |
| **86’d** | Item unavailable; may affect staffing needs |
| **Double** | Working two consecutive shifts (lunch + dinner) |
| **Split Shift** | A shift with an unpaid break in the middle (e.g., 11am-2pm, 5pm-10pm) |
| **Tip Pool** | Shared gratuity arrangement affecting scheduling preferences |
| **Food Handler Certificate** | Required certification for food service workers |

### 1.4 References

- Research Findings: `docs/plan/sched-2026-001/research_findings_sling_features.yaml`
- Plan Document: `docs/plan/sched-2026-001/plan.yaml`
- 7shifts Platform: https://www.7shifts.com/
- HotSchedules/Fourth: https://www.fourth.com/
- Homebase: https://joinhomebase.com/
- Restaurant365: https://www.restaurant365.com/

---

## 2. System Overview & Architecture

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENTS                                   │
│  ┌──────────────┐  ┌──────────────────┐  ┌──────────────────┐  │
│  │ Next.js Web   │  │ Flutter iOS App   │  │ Flutter Android  │  │
│  │ (Dashboard)   │  │                   │  │     App          │  │
│  └──────┬───────┘  └────────┬──────────┘  └────────┬─────────┘  │
│         │                   │                       │            │
│         └───────────┬───────┴───────────────────────┘            │
│                     │ RESTful API + WebSocket                    │
└─────────────────────┼────────────────────────────────────────────┘
                      │
┌─────────────────────┼────────────────────────────────────────────┐
│              API GATEWAY / LOAD BALANCER                          │
└─────────────────────┼────────────────────────────────────────────┘
                      │
┌─────────────────────┼────────────────────────────────────────────┐
│          SCHEDULING MICROSERVICE (Laravel)                        │
│  ┌──────────────────┴──────────────────┐                         │
│  │           REST API Layer             │                         │
│  │  (Controllers, Middleware, Sanctum)  │                         │
│  ├──────────────────────────────────────┤                         │
│  │           Service Layer              │                         │
│  │  (Business Logic, Validation, Rules) │                         │
│  ├──────────────────────────────────────┤                         │
│  │          Repository Layer            │                         │
│  │     (Eloquent Models, Queries)       │                         │
│  └──────────────────────────────────────┘                         │
│                                                                   │
│  ┌────────┐  ┌────────┐  ┌────────┐  ┌──────────┐              │
│  │ MySQL/ │  │ Redis  │  │ Queue  │  │   File   │              │
│  │ Postgres│  │ Cache  │  │ Worker │  │  Storage │              │
│  └────────┘  └────────┘  └────────┘  └──────────┘              │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 │ NATS Messaging
                                 ▼
                     ┌──────────────────────┐
                     │   Hiring System       │
                     │   (Employee Data)     │
                     └──────────────────────┘
```

### 2.2 Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Backend | Laravel (PHP 8.x) | RESTful API microservice |
| Database | MySQL or PostgreSQL | Primary data store |
| Cache | Redis | Session cache, schedule cache, real-time data |
| Queue | Laravel Queue (Redis/SQS) | Async job processing |
| Messaging | NATS | Inter-service communication (hiring sync) |
| Authentication | pizzasys (Central Auth Service) + AuthTokenStoreScopeMiddleware | Bearer tokens issued by pizzasys; validated via token introspection |
| File Storage | S3-compatible | Employee documents, exports |
| Web Frontend | Next.js (React) | Dashboard scheduling pages |
| Mobile | Flutter | iOS & Android apps |
| Real-time | WebSocket / Laravel Echo | Live schedule updates, messaging |
| Notifications | FCM, SMS gateway, Email | Multi-channel notification dispatch |

### 2.3 Multi-Tenant / Multi-Location Design

The system supports organizations with multiple locations:
- All data is scoped to an **Organization** (tenant)
- Each organization has one or more **Locations**
- Employees can be assigned to one or more locations
- Managers can be scoped to specific locations
- Schedules, budgets, and reports are filterable by location
- Data isolation between organizations is enforced at the database level

---

## 3. Stakeholders & User Roles

### 3.1 User Roles

| Role | Description | Scope |
|------|-----------|-------|
| **Admin** | Organization administrator with full system access | All locations, all features, system settings |
| **Manager** | Team/location manager responsible for scheduling and approvals | Assigned location(s), scheduling, time tracking, approvals |
| **Employee** | Staff member who views schedules, clocks in/out, and uses self-service features | Own schedule, own time records, messaging, requests |

### 3.2 Restaurant Positions

The system is designed for restaurant operations with the following common positions:

**Front of House (FOH):**
- Server, Host/Hostess, Bartender, Barback, Busser, Food Runner, Cashier, FOH Manager

**Back of House (BOH):**
- Line Cook, Prep Cook, Sous Chef, Head Chef/Executive Chef, Dishwasher, Expo (Expeditor), Pastry Chef, BOH Manager/Kitchen Manager

**Cross-functional:**
- General Manager, Assistant Manager, Shift Lead

Positions are configurable per organization. The above are default position templates for restaurant deployments.

### 3.3 Permission Matrix

| Feature | Admin | Manager | Employee |
|---------|-------|---------|----------|
| **Create/Edit Schedules** | ✅ All locations | ✅ Assigned locations | ❌ |
| **View Schedules** | ✅ All | ✅ Assigned locations | ✅ Own schedule |
| **Publish Schedules** | ✅ | ✅ | ❌ |
| **Create Shifts** | ✅ | ✅ | ❌ |
| **Claim Available Shifts** | ❌ | ❌ | ✅ |
| **Approve Shift Swaps** | ✅ | ✅ | ❌ (initiate only) |
| **Approve Time-Off** | ✅ | ✅ | ❌ (request only) |
| **Clock In/Out** | ❌ | ✅ (optional) | ✅ |
| **View Timesheets** | ✅ All | ✅ Assigned | ✅ Own |
| **Approve Timesheets** | ✅ | ✅ | ❌ |
| **Edit Timesheets** | ✅ | ✅ | ❌ |
| **Send Messages** | ✅ | ✅ | ✅ |
| **Create Group Chats** | ✅ | ✅ | ❌ |
| **Post to Newsfeed** | ✅ | ✅ (if permitted) | ❌ |
| **Create Announcements** | ✅ | ✅ | ❌ |
| **View Reports** | ✅ | ✅ (location-scoped) | ❌ |
| **Manage Labor Costs** | ✅ | ✅ (location-scoped) | ❌ |
| **Manage PTO Balances** | ✅ | ✅ | ✅ (view own) |
| **Assign Tasks** | ✅ | ✅ | ❌ |
| **Complete Tasks** | ❌ | ❌ | ✅ |
| **Manage Documents** | ✅ | ✅ (location employees) | ✅ (own) |
| **System Settings** | ✅ | ❌ | ❌ |
| **Manage Locations** | ✅ | ❌ | ❌ |
| **Manage Positions** | ✅ | ✅ | ❌ |
| **View Attendance** | ✅ | ✅ | ✅ (own) |
| **Manage Geofences** | ✅ | ❌ | ❌ |
| **Set Unavailability** | ❌ | ❌ | ✅ |
| **Set Notification Prefs** | ✅ (own) | ✅ (own) | ✅ (own) |

---

## 4. Functional Requirements

### 4.1 Scheduling

#### FR-SCHED-001: Shift Scheduling (Drag & Drop)
- **Priority:** MVP
- **Description:** Create and manage employee work schedules using a visual drag-and-drop interface. Build schedules in a calendar grid view with employees as rows and days/times as columns.
- **User Roles:** Admin/Manager create and edit; Employee views own schedule
- **Acceptance Criteria:**
  - Shifts can be created by clicking on a calendar cell
  - Shifts can be moved between employees/days via drag-and-drop
  - Shifts display start time, end time, position, and location
  - Schedule viewable by day, week, or custom period
  - Schedules filterable by location, position, employee, tags
  - Color-coded shifts for visual distinction between positions/locations
  - Real-time conflict indicators for overlapping shifts, overtime, budget violations
- **Business Rules:**
  - Only Admin/Manager can create/edit shifts
  - Shifts must have a start time, end time, and at least one assigned employee or be marked as "available"
  - Shift duration must be positive and within configurable max (e.g., 16 hours)
  - System validates against employee unavailability before allowing assignment

> **See also:** FR-EXCEL-001 (Named Shift Types) extends the DayPart concept with named shift codes (X1–X4 and combinations). FR-EXCEL-010 (Minimum Shift Duration) adds configurable minimum shift length enforcement. FR-EXCEL-011 (Store Operating Hours) adds per-location per-day open/close time validation. FR-EXCEL-015 (Configurable Week Start Day) supports non-Monday week starts.

#### FR-SCHED-002: Shift Templates
- **Priority:** MVP
- **Description:** Save commonly-used shift configurations as reusable templates for quick scheduling.
- **User Roles:** Admin/Manager create and apply templates
- **Acceptance Criteria:**
  - Any shift configuration can be saved as a named template
  - Templates store: start time, end time, position, location, break settings, tasks
  - Templates can be applied to create new shifts with one click
  - Templates can be edited and deleted
  - Template library is accessible from the schedule builder
- **Business Rules:**
  - Templates are organization-scoped
  - Template names must be unique within an organization

#### FR-SCHED-003: Schedule Templates
- **Priority:** MVP
- **Description:** Save entire weekly schedules as templates for replication to future weeks.
- **User Roles:** Admin/Manager create and apply schedule templates
- **Acceptance Criteria:**
  - Complete weekly schedule can be saved as a named template
  - Templates can be applied to any future week with one click
  - Applied templates create draft shifts (not immediately published)
  - Templates can be modified after application
- **Business Rules:**
  - When applying, system checks employee availability for the target week
  - Conflicts are flagged but do not block application (manager decides)

#### FR-SCHED-004: Shift Alarms / Reminders
- **Priority:** MVP
- **Description:** Automated push notifications to remind employees of upcoming shifts, reducing no-shows and late arrivals.
- **User Roles:** All users receive reminders for their shifts
- **Acceptance Criteria:**
  - Push notification sent before shift start (configurable timing: 30min, 1hr, 2hr, etc.)
  - Notification includes shift time, position, and location
  - Employees can configure their reminder preferences
  - Managers can set default reminder timing per organization/location
- **Business Rules:**
  - Default reminder: 1 hour before shift start
  - Reminders only sent for published schedules
  - Employees can disable reminders (but default is ON)

#### FR-SCHED-005: SMS Shift Alarms
- **Priority:** P2
- **Description:** Text message notifications for shift reminders, reaching employees even without the mobile app installed.
- **User Roles:** All users receive SMS reminders
- **Acceptance Criteria:**
  - SMS sent to employee's registered phone number before shift
  - SMS includes shift date, time, position, and location
  - Opt-in/opt-out management per employee
  - Delivery status tracking
- **Business Rules:**
  - Requires employee phone number verification
  - SMS costs may be billable (tracked per organization)
  - Respects employee SMS opt-out preferences

#### FR-SCHED-006: Shift Offers / Available Shifts
- **Priority:** MVP
- **Description:** Post open/unfilled shifts that employees can browse and claim, enabling self-scheduling.
- **User Roles:** Manager posts available shifts; Employee claims/applies
- **Acceptance Criteria:**
  - Managers can mark shifts as "available" instead of assigning to a specific employee
  - Available shifts appear in a dedicated "Available Shifts" section
  - Employees can apply to claim available shifts
  - Configurable: auto-assign first applicant OR manager approves from applicants
  - Slot limits: managers can limit how many employees can apply
  - Employees see only shifts matching their position(s) and location(s)
- **Business Rules:**
  - Employee must be qualified for the shift's position
  - Employee must not have a conflicting shift
  - Employee must not be unavailable for that time
  - Once assigned, shift moves from "available" to the employee's schedule

#### FR-SCHED-007: Time-Off Requests
- **Priority:** MVP
- **Description:** Digital submission and approval workflow for employee time-off requests.
- **User Roles:** Employee submits; Manager/Admin approves or denies
- **Acceptance Criteria:**
  - Employee can submit time-off requests with: date range, reason/type, notes
  - Manager sees pending requests with employee details and schedule impact
  - Manager can approve or deny with optional comment
  - Approved time-off is reflected on the schedule (blocked from scheduling)
  - Manager can find replacement coverage when approving
  - Request history viewable by employee and manager
- **Business Rules:**
  - System detects conflicts with existing scheduled shifts
  - If employee has shifts during requested time-off, manager is alerted
  - Approved time off blocks future shift assignment for those dates
  - PTO balance checked if PTO management is enabled (see FR-PTO-002)

#### FR-SCHED-008: Long-Term Scheduling
- **Priority:** MVP
- **Description:** Plan and view schedules weeks or months in advance for better workforce planning.
- **User Roles:** Admin/Manager create long-term schedules; Employee views
- **Acceptance Criteria:**
  - Schedule builder supports creating shifts for any future date
  - Calendar view can navigate to any future week/month
  - Long-term schedule can be published in advance
  - Employees see their long-range schedule in the app
- **Business Rules:**
  - No enforced maximum future date for scheduling
  - Long-term shifts still validate against known unavailability

#### FR-SCHED-009: Shift Swaps
- **Priority:** MVP
- **Description:** Allow employees to trade shifts with each other, subject to manager approval.
- **User Roles:** Employee initiates/accepts swaps; Manager approves
- **Acceptance Criteria:**
  - Employee A initiates swap request with Employee B for specific shifts
  - Employee B receives notification and can accept or decline
  - If Employee B accepts, Manager receives approval request
  - Manager approves or denies the swap
  - Approved swaps update both employees' schedules automatically
  - Swap history is viewable
- **Business Rules:**
  - Both employees must be qualified for each other's position
  - Neither employee can have a conflicting shift after swap
  - System checks unavailability for both employees
  - Overtime implications are calculated and shown to manager before approval

#### FR-SCHED-010: Employee Unavailability
- **Priority:** MVP
- **Description:** Employees set recurring or one-time unavailability windows visible during scheduling.
- **User Roles:** Employee sets unavailability; Manager/Admin view during scheduling
- **Acceptance Criteria:**
  - Employee can set one-time unavailability (specific date/time range)
  - Employee can set recurring unavailability (e.g., every Monday evening)
  - Unavailability is visible on the schedule grid as an overlay
  - System warns if scheduling an employee during unavailable times
  - Manager can override unavailability with confirmation
- **Business Rules:**
  - Unavailability submissions may require manager approval (configurable)
  - Recurring unavailability repeats until explicitly changed
  - Changes to unavailability do not affect already-published shifts

#### FR-SCHED-011: Day Parts
- **Priority:** MVP
- **Description:** Divide the day into named segments (morning, afternoon, evening, etc.) for easier categorization and filtering.
- **User Roles:** Admin configures day parts; All users see them
- **Acceptance Criteria:**
  - Admin can define custom day parts with name and time range (e.g., "Morning" 6AM-12PM)
  - Shifts can be assigned to/categorized by day parts
  - Schedule view filterable by day part
  - Day parts are organization-specific
- **Business Rules:**
  - Day part time ranges can overlap
  - Day parts are used for display/filtering, not constraint enforcement

#### FR-SCHED-012: Calendar Synchronization
- **Priority:** P2
- **Description:** Sync employee schedules with external calendar applications.
- **User Roles:** Employee connects their calendar; Admin enables feature
- **Acceptance Criteria:**
  - Generate iCal feed URL per employee for their schedule
  - Support Google Calendar subscription
  - Support Apple Calendar subscription
  - Support Outlook / iCal-compatible calendar subscription
  - Schedule changes auto-sync to external calendars
  - One-way sync: scheduling system → external calendar
- **Business Rules:**
  - iCal feed URLs are unique and revocable per employee
  - Only published schedule data is included in the feed
  - Feed refresh based on calendar app's polling interval

#### FR-SCHED-013: Auto-Assigning
- **Priority:** P2
- **Description:** Automatically assign employees to available shifts based on availability, qualifications, and fairness.
- **User Roles:** Admin/Manager triggers auto-assign
- **Acceptance Criteria:**
  - Manager can trigger auto-assign for unfilled shifts
  - System considers: employee availability, position qualifications, hours worked (fairness), overtime limits
  - Results are presented as suggestions for manager review before applying
  - Manager can accept, modify, or reject auto-assign suggestions
- **Business Rules:**
  - Distributes hours fairly across eligible employees
  - Respects overtime thresholds
  - Respects unavailability and time-off requests
  - Prioritizes employees who have worked fewer hours in the period
  - Does not auto-publish; creates draft assignments

#### FR-SCHED-014: Tags
- **Priority:** MVP
- **Description:** Custom labels for shifts to enable categorization, filtering, and organization.
- **User Roles:** Admin/Manager create and apply tags
- **Acceptance Criteria:**
  - Create custom tagged labels (e.g., "Training", "Event", "Holiday")
  - Apply one or more tags to any shift
  - Filter schedule view by tags
  - Tag management page (create, edit, delete, color assignment)
- **Business Rules:**
  - Tag names must be unique within an organization
  - Tags are soft-deleted (removing a tag doesn't delete associated shifts)

#### FR-SCHED-015: Mandatory Breaks
- **Priority:** MVP
- **Description:** Configure mandatory break rules that are enforced during shift scheduling.
- **User Roles:** Admin configures break rules; System enforces during scheduling
- **Acceptance Criteria:**
  - Define break rules: minimum break duration per shift length (e.g., 30min break for shifts > 6 hours)
  - Break rules apply automatically when shifts are created
  - Visual indicator on shifts showing break duration
  - System warns if a shift violates break rules
- **Business Rules:**
  - Break rules are configurable per organization/location (labor law compliance)
  - Breaks can be paid or unpaid (configurable)
  - Break duration is subtracted from paid hours for unpaid breaks

#### FR-SCHED-016: Conflict Detection
- **Priority:** MVP
- **Description:** Real-time alerts during scheduling for double-bookings, overtime, budget overruns, and other conflicts.
- **User Roles:** Displayed to Admin/Manager during scheduling
- **Acceptance Criteria:**
  - Real-time validation as shifts are created/moved
  - Conflict types detected:
    - Double booking (employee scheduled for overlapping shifts)
    - Overtime threshold warning (approaching or exceeding weekly hours limit)
    - Unavailability conflict (scheduled during unavailable time)
    - Time-off request conflict (scheduled during approved time off)
    - Qualification mismatch (employee not qualified for position)
    - Budget exceeded (labor cost exceeds set budget)
    - Clopening detected (insufficient rest between shifts)
  - Conflicts display visual indicators (color-coded warnings)
  - Conflicts can be overridden by manager with confirmation
- **Business Rules:**
  - Double-booking is a hard block (cannot be overridden without removing conflict)
  - Overtime, budget, and clopening are soft warnings (overridable)
  - Unavailability and time-off conflicts require explicit override

#### FR-SCHED-017: Multi-Location Scheduling
- **Priority:** MVP
- **Description:** Manage schedules across multiple business locations from a single organization account.
- **User Roles:** Admin sees all locations; Manager sees assigned locations
- **Acceptance Criteria:**
  - Create and manage multiple locations with name, address, and map coordinates
  - Filter schedule view by location
  - Assign employees to one or more locations
  - Cross-location employee visibility for admins
  - Compare labor costs and schedules across locations
  - Location-specific settings (break rules, overtime rules, geofences)
- **Business Rules:**
  - Each shift is associated with exactly one location
  - Employees can be assigned to multiple locations but can only work one shift at a time
  - Location-specific settings override organization defaults if set

---

### 4.2 Time Tracking & Attendance

#### FR-TIME-001: Mobile Time Tracking
- **Priority:** P2
- **Description:** Turn any smartphone into a time clock. Employees clock in/out from the mobile app with GPS verification.
- **User Roles:** Employee clocks in/out; Manager views/edits time entries
- **Acceptance Criteria:**
  - One-tap clock in/out button on mobile app
  - GPS location captured and recorded at clock-in and clock-out
  - Clock-in/out reminders via push notification
  - Break start/end tracking within a shift
  - Current shift status displayed prominently (clocked in/out, on break)
  - Time entries appear on timesheets automatically
- **Business Rules:**
  - Clock-in creates a TimeEntry record with start timestamp and GPS coordinates
  - Clock-out completes the TimeEntry with end timestamp and GPS coordinates
  - If geofencing is enabled, clock-in is validated against geofence (see FR-TIME-008)
  - Rounding rules configurable (nearest 5min, 15min, etc.)

#### FR-TIME-002: Kiosk Time Tracking
- **Priority:** P2
- **Description:** Dedicate a tablet or device as a shared time clock kiosk for on-site clocking.
- **User Roles:** Employee uses kiosk; Admin configures kiosk
- **Acceptance Criteria:**
  - Dedicated kiosk mode for a tablet/device
  - PIN-protected clock-in/out per employee
  - Kiosk displays current time and employee list
  - Supports multiple employees clocking in from the same device
  - Kiosk device can be locked to kiosk mode
- **Business Rules:**
  - Kiosk is associated with a specific location
  - Clock-in from kiosk automatically associates with that location
  - PIN must be unique per employee within the organization
  - Kiosk mode prevents access to other app features

#### FR-TIME-003: Timesheets
- **Priority:** P2
- **Description:** Automatic timesheet generation from clock-in/out data, with manager review and payroll export capabilities.
- **User Roles:** Employee views own; Manager reviews/approves team; Admin views all
- **Acceptance Criteria:**
  - Timesheets auto-generated from time entry data
  - View by employee, date range, location, or position
  - Display: clock-in time, clock-out time, break duration, total hours, overtime hours
  - Managers can edit timesheet entries for corrections (with audit trail)
  - Filter by various criteria (position, location, employee, date range)
  - Highlight discrepancies: missed clock-outs, double bookings, unclaimed shifts
- **Business Rules:**
  - Timesheet calculations: total hours = clock-out - clock-in - unpaid break duration
  - Overtime hours calculated based on configured overtime threshold
  - Edited entries are logged with reason, editor, and timestamp
  - Timesheets cannot be edited after payroll export (locked)

#### FR-TIME-004: Timesheet History
- **Priority:** P2
- **Description:** Access historical timesheet data for auditing, reference, and trend analysis.
- **User Roles:** Admin/Manager view historical data
- **Acceptance Criteria:**
  - View timesheets for any past date range
  - Audit trail of all timesheet modifications (who changed what, when, why)
  - Export historical data in CSV format
  - Search/filter historical timesheets
- **Business Rules:**
  - Historical data retained for configurable period (minimum 2 years)
  - Audit trail is immutable

#### FR-TIME-005: Timesheet Approvals
- **Priority:** P2
- **Description:** Manager workflow to review and approve timesheets before payroll export.
- **User Roles:** Manager approves; Admin approves all
- **Acceptance Criteria:**
  - Manager sees list of pending timesheets for their team
  - Individual timesheet approval with one click
  - Batch approval for multiple timesheets
  - Ability to flag entries for review/correction
  - Approval status tracking (pending, approved, flagged, rejected)
  - Approved timesheets locked from further editing
- **Business Rules:**
  - Only approved timesheets can be exported for payroll
  - Flagged timesheets require corrections before approval
  - Approval creates an immutable audit record

#### FR-TIME-006: Early Clock-In Prevention
- **Priority:** P2
- **Description:** Block employees from clocking in before their scheduled shift to prevent time theft.
- **User Roles:** Admin configures; System enforces
- **Acceptance Criteria:**
  - Configurable early clock-in window (e.g., 5, 10, or 15 minutes before shift)
  - Employees cannot clock in outside the window (button disabled or error message)
  - Clear notification to employee explaining why they cannot clock in yet
  - Admin can configure per-organization or per-location
- **Business Rules:**
  - If no shift is scheduled, early clock-in prevention does not apply (configurable)
  - Window setting: 0 = disabled (clock in anytime), 5/10/15/30 minutes
  - Clock-in time recorded as actual time (not shift start time)

#### FR-TIME-007: Auto Clock-Out
- **Priority:** P2
- **Description:** Automatically clock out employees who forget, preventing accidental overtime charges.
- **User Roles:** Admin configures; System executes automatically
- **Acceptance Criteria:**
  - Auto clock-out at configurable time after shift end (e.g., 30 min, 1 hr)
  - Auto clock-out if employee is clocked in for more than configurable maximum hours
  - Auto clock-out entry marked as "auto" in timesheet for manager review
  - Notification sent to employee and manager when auto clock-out occurs
- **Business Rules:**
  - Auto clock-out time recorded as shift end time OR max hours threshold
  - Auto clock-out entries require manager approval/review
  - Manager can adjust the actual clock-out time after auto clock-out

#### FR-TIME-008: Geofencing
- **Priority:** P2
- **Description:** GPS-based perimeter enforcement ensuring employees only clock in from authorized locations.
- **User Roles:** Admin configures geofences; Employee clock-in is validated
- **Acceptance Criteria:**
  - Define GPS perimeter (circle with configurable radius) around each work location
  - Employee must be within geofence to clock in via mobile app
  - GPS coordinates logged at clock-in and clock-out
  - IP address recognition as alternative for remote/office workers
  - Clear error message if employee is outside the geofence
  - Map visualization of geofence boundaries in admin settings
- **Business Rules:**
  - Geofence radius configurable per location (default: 100 meters)
  - IP address whitelisting as alternative to GPS
  - Kiosk clock-in bypasses geofence check (location verified by kiosk placement)
  - GPS accuracy threshold: reject if accuracy > configurable limit (e.g., 50m)

#### FR-TIME-009: Attendance Reports
- **Priority:** P3
- **Description:** Track and report on employee attendance patterns including tardiness, absences, and no-shows.
- **User Roles:** Admin/Manager view reports
- **Acceptance Criteria:**
  - Dashboard showing attendance overview per employee/team/location
  - Metrics: attendance rate, late arrivals, no-shows, sick call-outs
  - Trend charts over configurable date ranges
  - Filterable by employee, location, position, date range
  - Export to CSV/PDF
- **Business Rules:**
  - Attendance calculated from scheduled shifts vs. actual clock-in data
  - Late arrival = clock-in more than configurable grace period after shift start (default: 5 min)

#### FR-TIME-010: No-Show Tracking
- **Priority:** P3
- **Description:** Automatically detect and track when employees miss shifts entirely without notice.
- **User Roles:** System detects; Manager is notified; Admin views reports
- **Acceptance Criteria:**
  - No-show detection: employee did not clock in within configurable window after shift start
  - Automatic notification to manager when no-show is detected
  - No-show recorded in employee's attendance record
  - Pattern analysis: frequency of no-shows per employee
- **Business Rules:**
  - No-show detection window: configurable (default: 15 minutes after shift start)
  - No-show count tracked per employee per period
  - No-show events are logged with timestamp

#### FR-TIME-011: Sick Call-Out Tracking
- **Priority:** P3
- **Description:** Track and manage employee sick call-out events with replacement coverage workflow.
- **User Roles:** Employee reports sick; Manager manages replacement
- **Acceptance Criteria:**
  - Employee can report a sick call-out through the app
  - Manager notified of sick call-out with affected shift details
  - Replacement coverage workflow: suggest available qualified employees
  - Sick call-out recorded in attendance records
  - Sick call-out counted against sick leave balance (if PTO enabled)
- **Business Rules:**
  - Sick call-out triggers shift as "uncovered" if within 24 hours of shift start
  - System suggests replacement employees who are available and qualified

#### FR-TIME-012: Late Arrival Tracking
- **Priority:** P3
- **Description:** Track when employees clock in after their scheduled start time.
- **User Roles:** System detects; Manager notified
- **Acceptance Criteria:**
  - Late arrival detected: clock-in after shift start + grace period
  - Grace period configurable (default: 5 minutes)
  - Notification to manager when late arrival occurs
  - Late arrival logged in attendance record with minutes late
  - Late arrival pattern reporting
- **Business Rules:**
  - Grace period configurable per organization/location
  - Late arrival ≠ no-show (employee did eventually arrive)

#### FR-TIME-013: Break Attestation
- **Priority:** P3
- **Description:** Require employees to confirm whether they took or missed their scheduled breaks when clocking out.
- **User Roles:** Employee attests at clock-out; Manager reviews
- **Acceptance Criteria:**
  - At clock-out, employee prompted: "Did you take your scheduled break(s)?"
  - Options: "Yes, I took all breaks" / "No, I missed a break"
  - If break missed: record reason and trigger premium pay calculation if applicable
  - Break attestation data available in reports
- **Business Rules:**
  - Premium pay rate applied for missed breaks (configurable by labor jurisdiction)
  - Break attestation is immutable once submitted
  - Manager can view break attestation history per employee

> **See also:** FR-EXCEL-013 (VCI Tracking) adds tracking for voluntary/extra clock-ins outside scheduled shifts. FR-EXCEL-016 (Excused vs Unexcused Absences) extends attendance tracking with absence categorization.

---

### 4.3 Employee Breaks

#### FR-BREAK-001: Break Scheduling
- **Priority:** MVP
- **Description:** Schedule meal and rest breaks within shifts to comply with labor laws.
- **User Roles:** Admin configures rules; Manager/System assigns breaks to shifts
- **Acceptance Criteria:**
  - Define break rules: meal break and rest break durations per shift length
  - Assign breaks to shifts manually or via rules
  - Breaks display on shift details (start time, duration, type: meal/rest)
  - Configurable: paid vs. unpaid breaks
  - Break rules can vary by location (labor law compliance)
- **Business Rules:**
  - Example rule: shifts > 6 hours get a 30-minute meal break; shifts > 4 hours get a 15-minute rest break
  - Unpaid break time deducted from total paid hours
  - Break rules are enforced during scheduling (warnings if violated)

#### FR-BREAK-002: Automated Break Assignment
- **Priority:** P2
- **Description:** Automatically apply break rules to shifts based on configured policies.
- **User Roles:** Admin configures rules; System applies automatically
- **Acceptance Criteria:**
  - When a shift is created exceeding configured threshold, breaks auto-inserted
  - Break placement timing configurable (e.g., meal break at midpoint of shift)
  - Multiple break type support (meal, rest, personal)
  - Auto-assigned breaks can be manually adjusted by manager
- **Business Rules:**
  - Auto-assign runs on shift creation and shift duration change
  - Rules engine: IF shift_duration > X THEN add break_type with duration Y
  - Multiple rules can apply to a single shift

#### FR-BREAK-003: Break Reminders
- **Priority:** P2
- **Description:** Notify employees when it's time to take a break and when break time is ending.
- **User Roles:** Employee receives notifications
- **Acceptance Criteria:**
  - Push notification when it's time to start a break
  - Push notification when break is ending (5 minutes before)
  - Notifications tied to scheduled break times within shifts
- **Business Rules:**
  - Reminders only sent to currently clocked-in employees
  - Reminders respect employee notification preferences

#### FR-BREAK-004: Break Tracking & Reporting
- **Priority:** P3
- **Description:** Track and report on break compliance including time on break, missed breaks, and premium pay.
- **User Roles:** Admin/Manager view reports
- **Acceptance Criteria:**
  - Report: break adherence rate (breaks taken vs. scheduled)
  - Report: average break duration vs. scheduled
  - Report: missed breaks by employee/location/date range
  - Premium pay calculations for missed breaks
  - Exportable reports
- **Business Rules:**
  - Premium pay calculated based on configured rates per jurisdiction
  - Break compliance data feeds into labor cost calculations

---

### 4.4 Communication

#### FR-COMM-001: Private Messaging
- **Priority:** MVP
- **Description:** One-on-one direct messaging between any two users within the organization.
- **User Roles:** All users can send and receive private messages
- **Acceptance Criteria:**
  - Send text messages to any user in the organization
  - Image sharing support
  - Emoji and GIF support
  - Mark messages as unread
  - Real-time push notifications for new messages
  - Message search functionality
  - Online/offline status indicators
  - Read receipts (configurable)
- **Business Rules:**
  - Messages are stored persistently
  - Messages are encrypted in transit
  - Users can block/mute other users (Admin-only feature to restrict)

#### FR-COMM-002: Group Messaging
- **Priority:** P2
- **Description:** Group conversations for teams, departments, locations, or custom groups.
- **User Roles:** Admin/Manager create groups; All members participate
- **Acceptance Criteria:**
  - Create named group conversations
  - Auto-groups by location, department, or position
  - Custom groups with selected members
  - Image, GIF, and emoji support
  - Group notifications with configurable muting
  - Member management (add/remove members)
  - Group message search
- **Business Rules:**
  - Groups can be set to "read-only" for announcement-style channels
  - Maximum group size configurable (default: no limit)
  - Employee role cannot create groups (only Admin/Manager)

#### FR-COMM-003: Newsfeed / News Sharing
- **Priority:** MVP
- **Description:** Create newsfeed pages for distributing organizational information to specific groups.
- **User Roles:** Admin creates pages; Manager/Admin post; Assigned users view
- **Acceptance Criteria:**
  - Create topic-specific newsfeed pages (e.g., "Kitchen Updates", "Policy Changes")
  - Post updates, files, images, and videos to newsfeed pages
  - Target pages to specific groups, departments, or locations
  - Users can comment on posts
  - Searchable newsfeed history
  - Pinnable important posts
- **Business Rules:**
  - Newsfeed pages can be restricted by role/location (see FR-COMM-006)
  - Posts are ordered by recency, with pinned posts at top
  - Files/media have size limits (configurable, default: 10MB per upload)

#### FR-COMM-004: Announcements
- **Priority:** MVP
- **Description:** Urgent company-wide or scoped announcements that are prominently displayed and cannot be easily missed.
- **User Roles:** Admin/Manager create; All targeted users receive
- **Acceptance Criteria:**
  - Create announcements with title, body, and optional attachments
  - Target: organization-wide, location-specific, or position-specific
  - Announcements pinned at top of communication hub
  - Push notification delivery when announcement is published
  - Read/acknowledged tracking per recipient
  - Expiration date support (announcement auto-hides after date)
- **Business Rules:**
  - Announcements persist until manually removed or expired
  - Read tracking: percentage of recipients who have viewed
  - Maximum active announcements configurable (to prevent notification fatigue)

#### FR-COMM-005: BCC Messages
- **Priority:** P2
- **Description:** Send messages to multiple individuals simultaneously via BCC (blind carbon copy) functionality.
- **User Roles:** Admin/Manager send BCC messages
- **Acceptance Criteria:**
  - Select multiple recipients for a single message
  - Recipients do not see each other (BCC behavior)
  - Delivery confirmation per recipient
  - Usable for sensitive communications (individual feedback, etc.)
- **Business Rules:**
  - BCC limit configurable (default: 100 recipients per message)
  - BCC messages appear as private messages to each recipient

#### FR-COMM-006: Newsfeed Restrictions
- **Priority:** P3
- **Description:** Control who can post to and view specific newsfeed pages via role-based permissions.
- **User Roles:** Admin configures restrictions
- **Acceptance Criteria:**
  - Set posting permissions per newsfeed page (who can post)
  - Set viewing permissions per newsfeed page (who can view)
  - Role-based access control for newsfeed pages
  - Permissions manageable from admin settings
- **Business Rules:**
  - Default: all employees can view, only Admin/Manager can post
  - Restrictions apply: if user doesn't have view permission, page is hidden from them

---

### 4.5 Labor Cost Management

#### FR-LABOR-001: Labor Cost Management
- **Priority:** P2
- **Description:** Assign wages to employees and calculate labor costs in real-time as schedules are built.
- **User Roles:** Admin/Manager configure wages and view costs
- **Acceptance Criteria:**
  - Assign hourly wage per employee
  - Assign wages per position (employee inherits position wage if no override)
  - Real-time labor cost calculation as shifts are placed on schedule
  - View total labor cost per shift, per day, per week, per period
  - Labor cost comparison: scheduled vs. actual (from timesheets)
- **Business Rules:**
  - Employee wage > position wage > organization default wage (hierarchy)
  - Overtime hours calculated at configured overtime rate (default: 1.5x)
  - Labor costs include overtime premiums

> **See also:** FR-EXCEL-002 (Dual-Rate Pay Structure) extends wage tracking with base pay + performance pay per position.

#### FR-LABOR-002: Budgeting
- **Priority:** P2
- **Description:** Set weekly/daily labor budgets and receive warnings when schedules exceed them.
- **User Roles:** Admin/Manager set budgets; System alerts during scheduling
- **Acceptance Criteria:**
  - Set labor budget per location per time period (day/week/pay period)
  - Real-time budget tracking as schedule is built (progress bar/indicator)
  - Warning when schedule approaches budget (configurable threshold, e.g., 90%)
  - Alert when schedule exceeds budget
  - Budget vs. actual comparison after period ends
- **Business Rules:**
  - Budget exceeded is a soft warning (schedule can still be published)
  - Budget can be set in currency amount or hours
  - Historical budget adherence tracking

#### FR-LABOR-003: Overtime Tracking
- **Priority:** P2
- **Description:** Track and prevent overtime with configurable rules and real-time alerts during scheduling.
- **User Roles:** Admin configures overtime rules; Manager sees warnings during scheduling
- **Acceptance Criteria:**
  - Configurable overtime threshold per employee/organization (default: 40 hours/week)
  - Real-time overtime calculation during scheduling
  - Alert when employee approaches overtime threshold (configurable warning at, e.g., 35 hours)
  - Alert when overtime would be created by adding a shift
  - Overtime cost calculation with configurable multiplier
  - Overtime hours clearly delineated on timesheets
- **Business Rules:**
  - Weekly overtime: hours > threshold = overtime (1.5x by default)
  - Daily overtime support: hours > daily threshold = overtime (configurable)
  - Double time support: hours > higher threshold = double time (2x)
  - Overtime rules configurable per location (labor law compliance)

#### FR-LABOR-004: Clopening Prevention
- **Priority:** P2
- **Description:** Detect and prevent close-then-open shift patterns that give employees insufficient rest between shifts.
- **User Roles:** System detects; Manager warned during scheduling
- **Acceptance Criteria:**
  - Detection: when an employee has < configurable minimum rest hours between consecutive shifts
  - Visual warning on schedule grid
  - Configurable minimum rest period (default: 8 hours between shifts)
  - Alert to manager with details of the clopening pattern
  - Option to override with confirmation
- **Business Rules:**
  - Clopening detection evaluates consecutive shifts across day boundaries
  - Default minimum rest: 8 hours (configurable per organization/location)
  - Some jurisdictions require premium pay for clopening (configurable)

#### FR-LABOR-005: Holiday Pay
- **Priority:** P2
- **Description:** Configure holidays and automatically apply holiday pay rates to shifts on those dates.
- **User Roles:** Admin configures holidays and rates
- **Acceptance Criteria:**
  - Define organization holidays with dates
  - Set holiday pay multiplier (e.g., 1.5x, 2x)
  - Shifts on holiday dates automatically use holiday pay rate
  - Holiday pay reflected in labor cost calculations and timesheets
  - Recurring annual holidays support
- **Business Rules:**
  - Holiday pay multiplier applies to base wage
  - Holidays can be location-specific (different jurisdictions)
  - Overtime + holiday pay stacking rules configurable

#### FR-LABOR-006: Premium Pay
- **Priority:** P3
- **Description:** Support for various premium pay scenarios beyond overtime and holidays.
- **User Roles:** Admin configures; System calculates
- **Acceptance Criteria:**
  - Configurable premium pay rates for: overtime, holidays, missed breaks, split shifts, night differentials
  - Premium pay auto-calculated based on rules
  - Premium pay visible in timesheets and reports
  - Multiple premium pay types can apply to a single shift
- **Business Rules:**
  - Premium pay rules are additive by default (configurable stacking)
  - Night differential: configurable time range and rate multiplier
  - Split shift premium: configurable minimum gap duration and rate

#### FR-LABOR-007: Salary Support
- **Priority:** P3
- **Description:** Support for salaried employees alongside hourly staff in scheduling and reporting.
- **User Roles:** Admin manages employee pay types
- **Acceptance Criteria:**
  - Mark employees as salaried vs. hourly
  - Salaried employees can be scheduled without hourly wage calculations
  - Reports differentiate between hourly and salaried labor costs
  - Salaried employee hours tracked for budgeting purposes even without clock-in
- **Business Rules:**
  - Salaried employees do not generate overtime (configurable)
  - Salaried employee cost is annualized/period-based, not hourly

#### FR-LABOR-008: Labor vs. Revenue Tracking
- **Priority:** P3
- **Description:** Compare labor costs against revenue to maintain target labor cost percentages.
- **User Roles:** Admin/Manager view dashboards and reports
- **Acceptance Criteria:**
  - Input/import revenue data (manual entry or third-party integration)
  - Calculate labor cost as percentage of revenue per day/week/period
  - Set target labor cost percentage goals
  - Dashboard showing actual vs. target labor percentage
  - Historical trending of labor cost percentage
  - Comparison across locations
- **Business Rules:**
  - Revenue data can come from third-party integration or manual entry
  - Labor percentage = (total labor cost / total revenue) × 100
  - Alerting when labor percentage exceeds target threshold

---

### 4.6 Reporting & Analytics

#### FR-REPORT-001: Labor Cost Reports
- **Priority:** P3
- **Description:** Generate comprehensive labor cost reports for operational analysis and third-party payroll system consumption.
- **User Roles:** Admin/Manager generate and export reports
- **Acceptance Criteria:**
  - Customizable date range (weekly, bi-weekly, monthly, custom)
  - Employee hours summary: regular hours, overtime hours, break hours
  - Organized by employee, location, or position
  - Export formats: CSV, PDF
  - Custom pay period support
  - Include: wage rates, calculated labor costs, overtime costs, premium pay
- **Business Rules:**
  - Only approved timesheets included in labor cost reports
  - Reports include audit information (generated by, timestamp)
  - Data available via API for third-party payroll system consumption

#### FR-REPORT-002: Labor Reports
- **Priority:** P3
- **Description:** Analyze labor costs across multiple dimensions for operational insights.
- **User Roles:** Admin/Manager view reports
- **Acceptance Criteria:**
  - Labor cost breakdown by: employee, location, position, time period
  - Scheduled labor vs. actual labor comparison
  - Labor cost trends over time (charts)
  - Budget adherence reporting
  - Overtime cost analysis
  - Export to CSV/PDF
- **Business Rules:**
  - Reports use actual (timesheet) data where available, scheduled data otherwise
  - Multi-location comparison available for admin role

#### FR-REPORT-003: Revenue Reports
- **Priority:** P3
- **Description:** View revenue data alongside labor data for profitability analysis.
- **User Roles:** Admin/Manager view reports
- **Acceptance Criteria:**
  - Revenue by period (day/week/month)
  - Labor cost as percentage of revenue
  - Labor vs. revenue trend charts
  - Historical comparison (same period last year)
  - Filterable by location
- **Business Rules:**
  - Revenue data sourced from manual entry or third-party integration
  - Historical data retained for minimum 2 years

#### FR-REPORT-004: Attendance Reports
- **Priority:** P3
- **Description:** Track and report on employee attendance patterns.
- **User Roles:** Admin/Manager view reports
- **Acceptance Criteria:**
  - Attendance rate per employee/team/location
  - No-show frequency and trends
  - Late arrival frequency and average tardiness
  - Sick call-out frequency
  - Shift completion rate
  - Export to CSV/PDF
  - Date range filtering
- **Business Rules:**
  - Attendance metrics calculated from scheduled vs. actual time data
  - Configurable thresholds for "flagging" poor attendance patterns

---

### 4.7 PTO & Leave Management

#### FR-PTO-001: Time-Off Request Workflow
- **Priority:** MVP
- **Description:** Structured digital workflow for requesting, reviewing, and managing employee time-off.
- **User Roles:** Employee submits; Manager approves/denies
- **Acceptance Criteria:**
  - Employee submits request with: start date, end date, leave type, notes
  - Manager receives notification of pending request
  - Manager views: request details, employee's current schedule, team coverage impact
  - Manager approves or denies with optional comment
  - Approved time-off blocks scheduling for those dates
  - Request status visible to employee (pending/approved/denied)
  - Request history for both employee and manager
- **Business Rules:**
  - Concurrent time-off limit: configurable maximum employees off per day/location
  - Advance notice requirement: configurable minimum days before the requested date
  - Requests for past dates are rejected

#### FR-PTO-002: PTO Balance Management
- **Priority:** P3
- **Description:** Full PTO tracking with balances, caps, accruals, and leave type management.
- **User Roles:** Admin configures; Manager views team; Employee views own
- **Acceptance Criteria:**
  - Define leave types: vacation, sick, personal, bereavement, etc. (customizable)
  - Set PTO caps (maximum accrual per type per year)
  - Track real-time PTO balance per employee per leave type
  - PTO accrual rules: hourly accrual, monthly accrual, annual grant
  - Deduct from balance when time-off is approved
  - PTO balance visible on employee profile and time-off request form
  - Carryover rules: configurable max carryover to next year
- **Business Rules:**
  - Balance checked before approving a time-off request
  - Negative balance prevention (configurable: allow or block)
  - Accrual calculation runs on configurable schedule (per pay period, monthly, etc.)

---

### 4.8 Task Management

#### FR-TASK-001: Task Templates
- **Priority:** MVP
- **Description:** Create reusable task templates for recurring work items with checklists.
- **User Roles:** Admin/Manager create templates; All users view
- **Acceptance Criteria:**
  - Create named task templates with description
  - Include checklists with ordered subtask items
  - Templates categorized by location, position, or shift type
  - Template library accessible from task management section
  - Templates can be edited and archived
- **Business Rules:**
  - Templates are organization-scoped
  - Archived templates are not shown in active selection but preserved for history

#### FR-TASK-002: Shift Tasks
- **Priority:** MVP
- **Description:** Assign specific tasks to shifts or employees for each work period with completion tracking.
- **User Roles:** Manager assigns tasks; Employee completes
- **Acceptance Criteria:**
  - Assign tasks (from templates or ad-hoc) to specific shifts or employees
  - Tasks display as checklists on the employee's shift view
  - Employee can check off subtasks as completed from mobile
  - Task completion visible to manager in real-time
  - Manager can see: completed tasks, incomplete tasks, and who completed what
  - Task reminders during shift
- **Business Rules:**
  - Incomplete tasks logged for manager review
  - Task completion time recorded
  - Tasks can be recurring (auto-assigned with schedule template replication)

---

### 4.9 Employee Document Management

#### FR-DOC-001: Document Storage
- **Priority:** P2
- **Description:** Store employee documents (licenses, certifications, contracts) within employee profiles.
- **User Roles:** Admin/Manager upload; Employee views own
- **Acceptance Criteria:**
  - Upload documents to employee profiles (PDF, images, Word docs)
  - Document types: licenses, certifications, contracts, training records, ID documents
  - Unlimited document storage per employee
  - Document preview and download
  - Categorization by document type
  - Bulk upload support
- **Business Rules:**
  - File size limit configurable (default: 25MB per file)
  - Supported formats: PDF, JPEG, PNG, DOCX, DOC
  - Documents encrypted at rest

#### FR-DOC-002: Document Expiration Alerts
- **Priority:** P2
- **Description:** Set expiration dates on employee documents and receive proactive renewal reminders.
- **User Roles:** Admin/Manager manage; System sends alerts
- **Acceptance Criteria:**
  - Set expiration date on any document
  - Configurable alert timing: 30 days, 14 days, 7 days before expiration
  - Alert sent to manager and employee
  - Dashboard showing upcoming document expirations
  - Expired documents flagged in employee profile
- **Business Rules:**
  - Expired documents do not auto-delete but are flagged
  - Manager can prevent scheduling employee with expired required documents (configurable)

#### FR-DOC-003: Document Permissions
- **Priority:** P2
- **Description:** Control who can view sensitive employee documents with role-based access.
- **User Roles:** Admin configures permissions
- **Acceptance Criteria:**
  - Set document visibility: admin only, admin + manager, all (self-service)
  - Per-document or per-document-type permission settings
  - Employees always see their own documents
  - Audit log of document access
- **Business Rules:**
  - Default permission: Admin + Manager can view all; Employee can view own
  - PII-containing documents (ID, medical) restricted to Admin by default

---

### 4.10 Payroll Integration (Future Phase)

Payroll processing will be handled via integration with a third-party payroll provider (e.g., Gusto, ADP) through their API. Detailed specifications will be developed when this integration is prioritized. The scheduling system will expose approved timesheet data via API endpoints that the payroll integration can consume.

---

### 4.11 Mobile Application

#### FR-MOB-001: Mobile Schedule Access
- **Priority:** MVP
- **Description:** View and manage schedules from anywhere on iOS and Android.
- **Acceptance Criteria:**
  - View own schedule (employee) or team schedule (manager) on mobile
  - Day, week, and list view modes
  - Pull-to-refresh for latest schedule
  - Offline schedule viewing (cached from last sync)
  - Schedule changes trigger push notification

#### FR-MOB-002: Mobile Time Clock
- **Priority:** P2
- **Description:** Clock in/out from phone with GPS verification and break tracking.
- **Acceptance Criteria:**
  - One-tap clock-in/out from home screen
  - GPS location captured and verified (geofencing)
  - Break start/end tracking
  - Current shift status prominently displayed
  - Clock-in/out history viewable

#### FR-MOB-003: Mobile Push Notifications
- **Priority:** MVP
- **Description:** Receive all system notifications via push on iOS and Android.
- **Acceptance Criteria:**
  - Push notifications for all 30+ system event types
  - Notification center within the app
  - Notification preferences per type (enable/disable)
  - Badge count for unread notifications
  - Deep linking: tapping notification opens relevant screen

#### FR-MOB-004: Mobile Shift Swap
- **Priority:** MVP
- **Description:** Initiate and respond to shift swap requests from the mobile app.
- **Acceptance Criteria:**
  - Browse own shifts and initiate swap with another employee
  - Receive and respond to swap requests
  - View swap status (pending, accepted, declined)

#### FR-MOB-005: Mobile Time-Off Requests
- **Priority:** MVP
- **Description:** Submit and track time-off requests from the mobile app.
- **Acceptance Criteria:**
  - Submit time-off request with dates, leave type, and notes
  - View request status (pending/approved/denied)
  - View remaining PTO balance

#### FR-MOB-006: Mobile Task Management
- **Priority:** MVP
- **Description:** View and complete assigned tasks and checklists from the mobile app.
- **Acceptance Criteria:**
  - View tasks assigned to current/upcoming shifts
  - Check off subtask items
  - Task completion syncs in real-time

#### FR-MOB-007: Mobile Messaging
- **Priority:** MVP
- **Description:** Full messaging capabilities (private and group) on mobile.
- **Acceptance Criteria:**
  - Private messaging with all features (text, images, GIFs, emoji)
  - Group messaging participation
  - Real-time message delivery
  - Push notification for new messages

#### FR-MOB-008: Mobile Newsfeed
- **Priority:** MVP
- **Description:** View company newsfeed and announcements on mobile.
- **Acceptance Criteria:**
  - Browse newsfeed pages
  - View and comment on posts
  - View announcements prominently
  - Media support (images, videos)

#### FR-MOB-009: Mobile Available Shifts
- **Priority:** MVP
- **Description:** Browse and apply for open/available shifts from mobile.
- **Acceptance Criteria:**
  - View available shifts matching employee qualifications
  - Apply for available shifts with one tap
  - Notification when application is approved/denied

#### FR-MOB-010: Mobile Document Access
- **Priority:** P2
- **Description:** Access relevant job documents from the mobile app.
- **Acceptance Criteria:**
  - View own documents from profile
  - Download documents for offline access
  - Upload documents (photos/files) from mobile

#### FR-MOB-011: Mobile Schedule Management (Manager)
- **Priority:** P2
- **Description:** Create and edit schedules from the mobile app for managers.
- **Acceptance Criteria:**
  - Create and edit shifts from mobile
  - View team availability
  - Publish schedules from mobile
  - Simplified scheduling UI optimized for mobile (list-based rather than grid)

#### FR-MOB-012: Mobile Timesheet Approval (Manager)
- **Priority:** P2
- **Description:** Review and approve employee timesheets from the mobile app.
- **Acceptance Criteria:**
  - View pending timesheets for team
  - Approve/flag individual timesheets
  - View timesheet details with clock-in/out times

---

### 4.12 Integrations

#### FR-INT-003: Payroll Integration — Gusto (Future Phase)
- **Priority:** P3
- **Description:** Integration with Gusto payroll for employee import and timesheet export.
- **Acceptance Criteria:**
  - Import employee information from Gusto
  - Export approved timesheet data to Gusto
  - Two-way employee data sync

#### FR-INT-005: Calendar Integration
- **Priority:** P2
- **Description:** iCal feed generation for external calendar subscription.
- **Acceptance Criteria:**
  - Generate unique iCal feed URL per employee
  - Support: Google Calendar, Apple Calendar, Outlook, any iCal-compatible
  - Auto-update when schedule changes
  - One-way sync (scheduling system → calendar)

#### FR-INT-006: Public API
- **Priority:** P2
- **Description:** RESTful public API for third-party integrations and custom tooling.
- **Acceptance Criteria:**
  - Documented API endpoints for scheduling, time tracking, employees, reporting
  - API key authentication for third parties
  - Rate limiting per API key
  - Versioned API (v1, v2, etc.)
  - OpenAPI/Swagger documentation

---

### 4.13 Labor Compliance

#### FR-COMP-001: Break Law Compliance
- **Priority:** MVP
- **Description:** Tools to configure and enforce break law requirements by jurisdiction.
- **Acceptance Criteria:**
  - Configurable break rules per location (matching local labor laws)
  - Mandatory break scheduling enforcement
  - Break attestation for compliance evidence
  - Premium pay calculation for missed breaks
  - Break compliance reporting

#### FR-COMP-002: Overtime Compliance
- **Priority:** P2
- **Description:** Ensure overtime tracking and pay calculations comply with labor laws.
- **Acceptance Criteria:**
  - Configurable overtime rules per jurisdiction (weekly, daily, consecutive day)
  - Accurate overtime pay calculations (1.5x, 2x)
  - Proactive overtime warnings during scheduling
  - Overtime compliance reporting

#### FR-COMP-003: Certification Tracking
- **Priority:** P2
- **Description:** Track employee certifications and licenses with expiration alerts and scheduling constraints.
- **Acceptance Criteria:**
  - Record required certifications per position
  - Track certification status per employee
  - Expiration alerts (see FR-DOC-002)
  - Optionally prevent scheduling employee in position if certification expired
  - Certification compliance dashboard

#### FR-COMP-004: Clopening Prevention Compliance
- **Priority:** P2
- **Description:** Enforce minimum rest periods between shifts to comply with fair workweek legislation where applicable.
- **Acceptance Criteria:**
  - Configurable minimum rest hours between shifts per location
  - Warning/block when scheduling a clopening pattern
  - Premium pay for approved clopening (in jurisdictions that require it)
  - Audit trail of clopening overrides

---

### 4.14 Advanced / AI Features (Competitor-Inspired)

These features are identified from competitor analysis (Deputy, When I Work) and represent capabilities that go beyond Sling's current offering.

#### FR-AI-001: AI-Powered Auto Scheduling
- **Priority:** P3
- **Description:** One-click generation of complete schedules using AI that considers availability, qualifications, fairness, budget, and labor rules.
- **User Roles:** Admin/Manager triggers; System generates
- **Acceptance Criteria:**
  - Manager provides scheduling parameters (period, locations, budget)
  - AI generates optimized schedule considering: availability, qualifications, overtime limits, budget constraints, break rules, fairness (equitable hour distribution)
  - Generated schedule presented as a draft for review
  - Manager can accept, modify, or regenerate
  - Algorithm explanation/reasoning available
  - Improves over time with usage data
- **Business Rules:**
  - AI schedule must comply with all configured conflict rules
  - Employee preferences weighted in algorithm (preferred hours, max hours)
  - Fairness metric: standard deviation of hours across employees minimized

#### FR-AI-002: Demand Forecasting
- **Priority:** P3
- **Description:** Predict staffing requirements based on historical data, events, and other demand signals.
- **User Roles:** Admin/Manager view forecasts
- **Acceptance Criteria:**
  - Forecast labor demand based on historical revenue data
  - Factor in: day of week patterns, seasonality, special events
  - Suggest staffing levels per time period (day parts)
  - Forecast accuracy tracking and improvement
  - Visual forecast overlay on scheduling view
- **Business Rules:**
  - Requires minimum 3 months of historical data to generate forecasts
  - Forecast confidence levels displayed
  - Forecasts are suggestions, not auto-enforced

#### FR-AI-003: Performance Management
- **Priority:** P3
- **Description:** Track employee performance ratings and feedback to support development and scheduling decisions.
- **User Roles:** Manager provides feedback; Admin views all; Employee views own
- **Acceptance Criteria:**
  - Manager can rate employees on configurable performance dimensions
  - Feedback notes per employee over time
  - Performance scores visible in employee profile
  - Optional: performance score weighted in auto-scheduling algorithm
  - Performance trend tracking
- **Business Rules:**
  - Performance data is confidential (manager + admin visibility only, employee sees own)
  - Performance reviews configurable schedule (monthly, quarterly, annually)

#### FR-AI-004: Employee Engagement (Shift Pulse)
- **Priority:** P3
- **Description:** End-of-shift micro-surveys to monitor team sentiment and engagement in real-time.
- **User Roles:** Employee submits pulse; Manager/Admin view aggregates
- **Acceptance Criteria:**
  - At clock-out, optional 1-2 question pulse survey (e.g., "How was your shift?" 1-5 stars)
  - Anonymous aggregation for privacy
  - Manager dashboard with engagement trends
  - Alerts for sudden engagement drops
  - Configurable questions and frequency
- **Business Rules:**
  - Pulse surveys are always optional for employees
  - Data is anonymized when fewer than 5 responses per period (privacy threshold)
  - Engagement data never linked to individual scheduling decisions

#### FR-AI-005: Fair Workweek Compliance Engine
- **Priority:** P3
- **Description:** Comprehensive tools for managing fair workweek / predictive scheduling laws.
- **User Roles:** Admin configures rules per jurisdiction; System enforces
- **Acceptance Criteria:**
  - Configurable rules per location matching local fair workweek legislation
  - Advance notice requirements (e.g., 14 days notice of schedule)
  - Schedule change penalty tracking and premium pay
  - Right-to-rest enforcement (minimum hours between shifts)
  - Access-to-work requirements (offering hours to existing employees before new hires)
  - Audit-ready compliance reports
- **Business Rules:**
  - Rules vary by jurisdiction; system must support multiple rule sets
  - Penalty pay auto-calculated when schedule changes violate notice period
  - Compliance audit export for legal review

---

### 4.15 Restaurant Operations

#### FR-REST-001: Station & Section Management
- **Priority:** MVP
- **Description:** Manage kitchen stations and FOH sections to ensure proper coverage during each shift.
- **User Roles:** Admin/Manager configure stations and sections; system validates during scheduling
- **Acceptance Criteria:**
  - Create/manage kitchen stations (grill, sauté, fry, salad, pastry, dish)
  - Create/manage FOH sections (groups of tables assigned to servers)
  - Assign qualified employees to stations/sections per shift
  - Station coverage validation during scheduling (ensure all stations staffed)
  - Sections show table count and capacity for workload balancing
  - Visual indicator on schedule when a station/section is unstaffed
- **Business Rules:**
  - Each station/section belongs to a specific location
  - Employees must be qualified for a station before assignment
  - System warns (soft block) if any required station is unstaffed during a shift period

#### FR-REST-002: Side Work Assignment
- **Priority:** MVP
- **Description:** Define and assign pre/post-shift side work tasks to ensure fair distribution and completion tracking.
- **User Roles:** Admin/Manager define templates; System auto-assigns; Employee completes
- **Acceptance Criteria:**
  - Define side work task templates per role (opening, mid, closing)
  - Auto-assign side work based on shift type (open, mid, close)
  - Track side work completion with checklist
  - Fair rotation of undesirable side work tasks
  - Side work visible on employee's shift detail view
- **Business Rules:**
  - Side work templates are configurable per location and role
  - Fair rotation algorithm tracks assignment history to distribute evenly
  - Incomplete side work flagged for manager review

#### FR-REST-003: Food Safety Certification Tracking
- **Priority:** MVP
- **Description:** Track and enforce food safety certifications required for restaurant employees.
- **User Roles:** Admin/Manager manage certifications; System enforces during scheduling
- **Acceptance Criteria:**
  - Track certifications: Food Handler, ServSafe, TIPS/alcohol, allergen training
  - Expiration date tracking with advance alerts (30/60/90 day)
  - Block scheduling of employees with expired required certifications
  - Dashboard showing certification status across all staff
  - Document upload for certification proof
- **Business Rules:**
  - Required certifications are configurable per position per location
  - Expired certification is a hard block for scheduling (configurable to soft warning)
  - Alerts sent to both employee and manager at 90, 60, and 30 days before expiry

#### FR-REST-004: Peak Hour & Demand-Based Scheduling
- **Priority:** MVP
- **Description:** Define and enforce minimum staffing levels during peak restaurant hours.
- **User Roles:** Admin/Manager configure peak rules; System validates during scheduling
- **Acceptance Criteria:**
  - Define peak hours per location per day of week (lunch rush, dinner rush)
  - Set minimum staffing levels per station/section during peak hours
  - Visual warnings when peak hour coverage is insufficient
  - Historical demand data integration for scheduling recommendations
  - Local event consideration for staffing adjustments
- **Business Rules:**
  - Peak hour rules are location-specific and day-of-week specific
  - Understaffing during peak hours is a soft warning (overridable by manager)
  - Minimum staffing levels can be set for total FOH, total BOH, and per-station

#### FR-REST-005: Tip Pool Configuration
- **Priority:** P2
- **Description:** Configure and track tip pool groups to ensure fair scheduling of tip-eligible shifts.
- **User Roles:** Admin configures tip pools; Manager views distribution; Employee views own eligibility
- **Acceptance Criteria:**
  - Define tip pool groups per location (FOH pool, bar pool, etc.)
  - Mark shifts as tip-eligible or non-tip-eligible
  - Track tip pool membership for scheduling equality
  - Ensure fair tip-pool-eligible shift distribution among qualified staff
- **Business Rules:**
  - Tip pool groups are location-specific
  - System tracks tip-eligible hours per employee for fair distribution reporting
  - Tip pool configuration is tracking/reporting only — system does not process actual tip payments

#### FR-REST-006: Split Shift Support
- **Priority:** P2
- **Description:** Support split shifts common in restaurants (e.g., lunch service + dinner service with unpaid break).
- **User Roles:** Admin/Manager create split shifts; Employee views
- **Acceptance Criteria:**
  - Create split shifts with unpaid break in the middle
  - Display split shifts clearly in calendar view (visually distinct from continuous shifts)
  - Calculate total worked hours correctly (excluding unpaid break)
  - Compliance rules for minimum break duration between split shift segments
- **Business Rules:**
  - Split shift minimum break configurable per location (default: 2 hours)
  - Split shift premium pay calculated if required by jurisdiction (see FR-LABOR-006)
  - Total hours for overtime calculation include only worked segments

#### FR-REST-007: Training & Onboarding Shifts
- **Priority:** P2
- **Description:** Support training shifts where new employees shadow experienced staff before solo scheduling.
- **User Roles:** Admin/Manager create training shifts; System tracks progress
- **Acceptance Criteria:**
  - Mark shifts as training shifts with assigned trainer
  - Track employee training progress per position/station
  - Shadow shift support (trainee paired with experienced staff)
  - Training completion requirements before solo scheduling
- **Business Rules:**
  - Training shifts are tagged distinctly on the schedule
  - Trainee cannot be scheduled solo on a station until training is marked complete
  - Training completions are logged with trainer sign-off

> **See also:** FR-EXCEL-009 (Cross-Training Matrix) adds a station-by-employee proficiency matrix with scored proficiency levels (1–5) per station.

#### FR-REST-008: Seasonal & Event Staffing
- **Priority:** P2
- **Description:** Manage seasonal employees and event-based staffing needs common in restaurant operations.
- **User Roles:** Admin/Manager manage seasonal staff and events
- **Acceptance Criteria:**
  - Seasonal staff management with contract start/end dates
  - Event scheduling (catering, private dining, holidays)
  - Temporary staff augmentation tracking
  - Seasonal availability patterns
- **Business Rules:**
  - Seasonal employees auto-deactivated after contract end date
  - Event shifts can be created outside normal operating hours
  - Seasonal staff flagged distinctly in reporting

---

### 4.16 Excel-Derived Operational Features

These functional requirements are derived from analysis of a production Excel scheduling workbook used across 30+ restaurant locations. They capture real-world operational patterns not covered by competitor-inspired features. No actual data (names, store IDs, sales figures) is included — only feature structures and workflow patterns.

#### 4.16.1 Scheduling Mechanics

##### FR-EXCEL-001: Named Shift Types
- **Priority:** P2
- **Description:** Define named shift types corresponding to distinct day-part blocks — Opening (X1), Lunch (X2), Dinner (X3), Closing (X4) — and composite shift codes for multi-block coverage (X1/2, X2/3, X3/4, X1/2/3, X2/3/4, XALL). Supplements the existing DayPart system (FR-SCHED-011) with explicit shift-type codes usable in scheduling and reporting.
- **User Roles:** Admin configures shift types; Manager applies to shifts; Employee views
- **Acceptance Criteria:**
  - Admin can create and configure named shift types with unique codes (e.g., X1, X2, X3, X4)
  - Each shift type maps to a time range derived from the associated DayPart(s)
  - Composite shift types (e.g., X1/2, XALL) automatically span the union of their component DayPart time ranges
  - Shifts can be assigned a shift type in addition to start/end times
  - Schedule views filterable and color-coded by shift type
  - Shift type codes appear on printed and exported schedules
- **Business Rules:**
  - Shift types are organization-scoped and configurable
  - Shift type codes must be unique within an organization
  - Composite codes must reference valid component shift types
  - Shift types supplement, not replace, DayParts — a shift can have both a DayPart and a shift type

##### FR-EXCEL-010: Minimum Shift Duration
- **Priority:** P2
- **Description:** Enforce a configurable minimum shift length (e.g., 4-hour minimum) to prevent uneconomical short shifts. The system warns or blocks creation of shifts shorter than the minimum.
- **User Roles:** Admin configures minimum; System enforces during scheduling
- **Acceptance Criteria:**
  - Admin can set a minimum shift duration per organization or per location (in hours)
  - System displays a warning when a shift is created below the minimum duration
  - Configurable behavior: soft warning (overridable) or hard block
  - Existing shifts below the minimum are flagged in a report but not auto-modified
  - Minimum duration visible in scheduling settings
- **Business Rules:**
  - Default minimum: 4 hours (configurable)
  - Minimum applies to regular shifts only — training shifts may have a separate minimum
  - Enforcement mode (warn vs. block) configurable per organization

##### FR-EXCEL-011: Store Operating Hours
- **Priority:** P1
- **Description:** Configure per-location per-day-of-week open and close times. Shifts are validated against operating hours to prevent scheduling outside business hours.
- **User Roles:** Admin configures operating hours per location; System validates during scheduling
- **Acceptance Criteria:**
  - Admin can set open time and close time for each day of the week per location
  - Support for locations closed on specific days (no operating hours)
  - System warns when a shift extends beyond operating hours
  - Operating hours displayed as a visual overlay on the schedule grid
  - Support for overnight operating hours (close time past midnight)
- **Business Rules:**
  - Operating hours are location-specific and day-of-week-specific
  - Shifts extending beyond operating hours trigger a soft warning (overridable)
  - Operating hour changes do not retroactively affect published schedules

##### FR-EXCEL-015: Configurable Week Start Day
- **Priority:** P2
- **Description:** Support configurable week start day per organization (e.g., Tuesday→Monday instead of the default Monday→Sunday). Affects schedule views, weekly hour calculations, and overtime tracking.
- **User Roles:** Admin configures; System applies globally for the organization
- **Acceptance Criteria:**
  - Admin can set the week start day (Monday through Sunday) in organization settings
  - Schedule grid, weekly views, and weekly summary reports respect the configured week start
  - Overtime calculations use the configured week boundary
  - Weekly hour totals calculated from the configured week start day
- **Business Rules:**
  - Default week start: Monday
  - Changing the week start day recalculates weekly summaries going forward; historical data retains its original week boundaries
  - Week start day is organization-scoped (all locations within an organization share the same week start)

#### 4.16.2 Employee Management

##### FR-EXCEL-002: Dual-Rate Pay Structure
- **Priority:** P1
- **Description:** Support a base pay rate plus a performance pay rate per position. Positions follow a configurable hierarchy (e.g., SP, M, M-T, SM, AM, CM) with distinct base and performance rates at each level. Total pay = base + performance.
- **User Roles:** Admin configures position pay rates; Manager views labor costs with dual-rate breakdown
- **Acceptance Criteria:**
  - Each position can have a base hourly rate and a performance hourly rate
  - Position hierarchy is configurable with display order
  - Employee total hourly cost = base rate + performance rate for their position
  - Labor cost reports show base vs. performance pay breakdown
  - Dual-rate structure reflected in timesheets, budgets, and labor percentage calculations
  - Override capability: employee-level base and/or performance rate overrides
- **Business Rules:**
  - Performance rate can be zero (base-only positions)
  - Overtime multiplier applies to combined rate (base + performance) unless configured otherwise
  - Dual-rate structure extends the existing wage hierarchy (employee override > position rate > org default)

##### FR-EXCEL-003: Position Max Hours
- **Priority:** P2
- **Description:** Configure maximum weekly hours per position (e.g., SM=50h, AM=55h, CM=60h) that supplement the organization-wide overtime threshold. Enables position-specific hour caps reflecting different role expectations.
- **User Roles:** Admin configures per-position max hours; System enforces during scheduling
- **Acceptance Criteria:**
  - Admin can set a maximum weekly hours value per position
  - System warns when scheduling an employee beyond their position's max hours
  - Position max hours visible in the scheduling conflict panel
  - Reports show hours vs. position max hours per employee
- **Business Rules:**
  - Position max hours is a soft warning (overridable by manager)
  - If an employee holds multiple positions, the highest max hours applies
  - Position max hours is independent of the organization overtime threshold

##### FR-EXCEL-004: Employment Classification
- **Priority:** P1
- **Description:** Track part-time (PT) vs. full-time (FT) status with configurable hour caps (e.g., PT max 28h, FT target 40h). Also track tax classification (W-2 employee vs. 1099 contractor) for compliance and reporting.
- **User Roles:** Admin configures classifications; Manager views during scheduling; System enforces hour caps
- **Acceptance Criteria:**
  - Employee profile includes employment type (PT/FT) with configurable hour thresholds
  - PT employees: system warns when scheduled hours exceed PT max (default: 28h)
  - FT employees: system alerts when scheduled hours fall significantly below FT target (default: 40h)
  - Tax classification field (W-2 / 1099) tracked per employee
  - 1099 contractors distinguished in labor cost reports, timesheets, and tax-related exports
  - Bulk filter employees by employment type and tax classification
- **Business Rules:**
  - PT max hours and FT target hours are configurable per organization
  - PT hour cap is a soft warning (overridable) to prevent accidental FT-level scheduling
  - 1099 contractors are excluded from overtime calculations and benefit accruals
  - Tax classification changes are audit-logged

##### FR-EXCEL-005: Availability Preference Codes
- **Priority:** P2
- **Description:** Extend employee unavailability (FR-SCHED-010) with structured preference codes: OA (Open Availability), AM (Morning only), PM (Evening only), SS (Split Shift willing), plus free-text notes. Provides richer availability data for scheduling.
- **User Roles:** Employee sets preferences; Manager views during scheduling
- **Acceptance Criteria:**
  - Employee can select one or more availability preference codes from a predefined list
  - Free-text notes field for additional availability context
  - Preference codes visible on the scheduling grid as employee badges/icons
  - Schedule builder can filter employees by availability preference code
  - Preference codes configurable per organization (admin can add/rename codes)
- **Business Rules:**
  - Preference codes are informational (soft guidance), not hard constraints
  - OA (Open Availability) is the default if no preference is set
  - Preferences supplement, not replace, the existing unavailability window system

##### FR-EXCEL-006: Extended Employee Profile
- **Priority:** P3
- **Description:** Capture additional employee profile data observed in production scheduling: date of birth, family status, car ownership, new team member flag, and uniform tracking (issued Y/N, shirt count). Supports operational decision-making.
- **User Roles:** Admin/Manager maintain extended profile; Employee views own
- **Acceptance Criteria:**
  - Employee profile includes optional fields: DOB, family status, car ownership (Y/N), new team member flag
  - Uniform tracking: issued (Y/N), shirt count, size
  - Extended profile fields visible on employee detail page
  - Fields are optional — not required for employee creation
  - New team member flag auto-set based on hire date (configurable threshold, e.g., first 90 days)
- **Business Rules:**
  - DOB and family status are PII — encrypted at rest and restricted to Admin/Manager visibility
  - Car ownership is used for informational/carpool coordination purposes only
  - New team member flag automatically clears after the configurable threshold period

##### FR-EXCEL-007: Employee Safety Score
- **Priority:** P2
- **Description:** Track a DA Safety Score per employee (numeric value tracked over time). The score factors into scheduling priority and station assignment decisions.
- **User Roles:** Manager enters/updates scores; Admin views all; Employee views own
- **Acceptance Criteria:**
  - Numeric safety score per employee (configurable scale, e.g., 0–100)
  - Score history tracked with timestamps and optional notes
  - Safety score visible on employee profile and in scheduling views
  - Sorting/filtering employees by safety score during scheduling
  - Optional: low safety score triggers a soft warning when assigning to certain stations
- **Business Rules:**
  - Safety score is manager-entered (not auto-calculated)
  - Score updates are audit-logged with the updating manager's identity
  - Low score threshold configurable per organization — triggers advisory alert only

##### FR-EXCEL-008: Tenure Tracking & Milestones
- **Priority:** P2
- **Description:** Automatically calculate days since hire and months of tenure per employee. Award milestone badges at configurable thresholds (e.g., 90-day, 6-month, 1-year). Display visual indicators on the schedule.
- **User Roles:** System calculates automatically; Manager/Employee view milestones
- **Acceptance Criteria:**
  - Employee profile shows days since hire and months of tenure (auto-calculated from hire_date)
  - Configurable milestone thresholds with names and badge/icon
  - Milestone badges displayed on schedule grid next to employee name
  - Notification sent to manager when an employee reaches a milestone
  - Milestone history viewable on employee profile
- **Business Rules:**
  - Tenure calculated from hire_date to current date (no deductions for leave)
  - Default milestones: 90 days, 6 months, 1 year, 2 years (configurable)
  - Milestones are organization-scoped and configurable

#### 4.16.3 Station & Training

##### FR-EXCEL-009: Cross-Training Matrix
- **Priority:** P1
- **Description:** Maintain a station-by-employee proficiency matrix tracking which employees are trained on which stations (e.g., OP, M, L, C, D mapped to configurable station names). Each cell records a proficiency level (1–5). Used by auto-scheduling for coverage optimization and displayed as a visual matrix for managers.
- **User Roles:** Manager maintains matrix; Admin views all; System uses for scheduling
- **Acceptance Criteria:**
  - Visual matrix view: rows = employees, columns = stations, cells = proficiency level (1–5)
  - Manager can update proficiency levels per employee per station
  - Proficiency levels: 1 (Beginner), 2 (Basic), 3 (Competent), 4 (Proficient), 5 (Expert)
  - Auto-scheduling considers proficiency when assigning employees to stations
  - Filter matrix by location, position, or minimum proficiency level
  - Export matrix to CSV/PDF for training planning
- **Business Rules:**
  - Proficiency level 0 or blank = not trained (cannot be assigned to that station)
  - Minimum proficiency level for solo station assignment configurable per station (default: 3)
  - Proficiency updates are audit-logged
  - Cross-training matrix extends the existing TrainingRecord entity with station-level granularity

#### 4.16.4 Time & Attendance

##### FR-EXCEL-013: VCI (Voluntary Clock-In) Tracking
- **Priority:** P3
- **Description:** Track voluntary/extra clock-ins when employees work outside their scheduled shifts (e.g., coming in to help during a rush). Differentiate VCI entries from scheduled clock-ins in timesheets and labor cost calculations.
- **User Roles:** Employee clocks in voluntarily; Manager reviews and approves VCI entries
- **Acceptance Criteria:**
  - If an employee clocks in without a matching scheduled shift, the time entry is flagged as VCI
  - VCI entries visually distinguished in timesheets (badge/icon)
  - Manager approval required for VCI entries before they count toward labor costs
  - VCI hours tracked separately in labor reports
  - Report showing VCI frequency per employee
- **Business Rules:**
  - VCI entries require manager approval to be included in payable hours
  - Unapproved VCI entries are excluded from overtime calculations
  - VCI clock-in follows the same geofence and early clock-in rules as scheduled clock-ins

##### FR-EXCEL-014: Hours Wanted vs Hours Given
- **Priority:** P2
- **Description:** Track each employee's desired weekly hours and compare against actual scheduled hours. Alert managers when employees consistently receive fewer hours than desired.
- **User Roles:** Employee sets desired hours; Manager views variance; System alerts
- **Acceptance Criteria:**
  - Employee profile includes a "desired weekly hours" field
  - Dashboard/report showing desired vs. actual scheduled hours per employee per week
  - Variance calculation: actual scheduled − desired hours
  - Alert to manager when an employee's actual hours fall below desired hours for a configurable number of consecutive weeks (default: 2)
  - Sorting employees by hours deficit during shift assignment (suggest under-scheduled employees first)
- **Business Rules:**
  - Desired hours is employee-entered (self-service)
  - Hours deficit alert is advisory only — does not block scheduling
  - Desired hours factor into auto-scheduling fairness algorithm as a weighting input

##### FR-EXCEL-016: Excused vs Unexcused Absences
- **Priority:** P2
- **Description:** Categorize employee absences as excused or unexcused. Track counts separately with different impact on attendance scoring and reporting. Enhances the existing attendance tracking (FR-TIME-009, FR-TIME-010).
- **User Roles:** Manager categorizes absences; Admin views reports; Employee views own record
- **Acceptance Criteria:**
  - When recording a no-show or absence, manager can mark it as excused or unexcused
  - Separate counters for excused and unexcused absences per employee per period
  - Attendance reports show excused vs. unexcused breakdown
  - Configurable thresholds for unexcused absence alerts (e.g., alert at 3 unexcused absences per month)
  - Absence category editable by manager after initial recording (with audit trail)
- **Business Rules:**
  - Default category is unexcused unless explicitly set to excused by manager
  - Excused absences do not negatively impact attendance score
  - Unexcused absence count used in attendance pattern reporting and employee review data

#### 4.16.5 Recognition & Culture

##### FR-EXCEL-017: Employee Recognition System
- **Priority:** P2
- **Description:** Structured status letter / recognition system supporting multiple letter types: Thank You (O), Performance Reduction (P), Attendance Reduction (A), Great Job (G), Suspension (SA), Welcome (W), Training Report (CDV). Each letter is tracked per employee with dates.
- **User Roles:** Manager creates recognition entries; Admin views all; Employee views own
- **Acceptance Criteria:**
  - Predefined recognition/action letter types with configurable codes and names
  - Manager can create a letter/recognition entry for an employee with: type, date, notes
  - Employee profile shows recognition history (chronological list)
  - Filter employees by recognition type (e.g., show all employees with a recent "Great Job")
  - Summary counts per recognition type per employee visible on profile
  - Recognition types configurable per organization (admin can add/rename types)
- **Business Rules:**
  - Recognition entries are append-only (cannot be deleted, only voided with a reason)
  - Negative actions (Performance Reduction, Suspension) restricted to Admin/Manager with appropriate permission
  - Recognition data is included in employee record exports for HR review

#### 4.16.6 Analytics & Reporting

##### FR-EXCEL-019: Printable Schedule View
- **Priority:** P2
- **Description:** Generate a print-optimized schedule format showing employee name, position, and daily IN/OUT times for the week. Designed for break room posting.
- **User Roles:** Manager generates and prints; Employees view posted schedule
- **Acceptance Criteria:**
  - Print-optimized layout: table with employee rows and day columns showing IN/OUT times
  - Include employee name, position, and shift type per day
  - Page breaks and formatting optimized for standard paper sizes (Letter, A4)
  - Option to include or exclude position, location, and notes columns
  - PDF export for digital distribution in addition to direct print
  - Header includes week dates, location name, and generation timestamp
- **Business Rules:**
  - Only published schedules can be printed/exported
  - Printable view excludes wage, cost, and other sensitive data
  - PDF export respects the same data visibility rules as the web schedule view

##### FR-EXCEL-020: Visual Position Coverage Chart
- **Priority:** P2
- **Description:** Hourly timeline chart showing shift blocks (OPEN, LUNCH, DINNER, CLOSE) per position. Highlights coverage gaps where a position is unstaffed during operating hours. Serves as a manager planning tool for identifying scheduling holes.
- **User Roles:** Manager views during scheduling; Admin views for reporting
- **Acceptance Criteria:**
  - Horizontal timeline (hours of the day) with rows per position
  - Shift blocks rendered as colored bars labeled with shift type (OPEN, LUNCH, DINNER, CLOSE)
  - Coverage gaps highlighted in red where a position has no assigned employee
  - Filter by location, day, and position group (FOH/BOH)
  - Hover/click on a gap to see suggested available employees
  - Overlay operating hours to distinguish gaps within vs. outside business hours
- **Business Rules:**
  - Coverage chart uses operating hours (FR-EXCEL-011) to determine the relevant time window
  - Gaps outside operating hours are not flagged as coverage issues
  - Coverage chart is read-only — shift assignment is done via the main schedule builder

---

## 5. Non-Functional Requirements

### 5.1 Performance

| ID | Requirement | Target |
|----|-----------|--------|
| NFR-PERF-001 | API response time (95th percentile) | < 200ms for reads, < 500ms for writes |
| NFR-PERF-002 | Schedule grid rendering (100 employees × 7 days) | < 2 seconds initial load |
| NFR-PERF-003 | Concurrent users per organization | Support 500+ simultaneous users |
| NFR-PERF-004 | Notification delivery latency | Push: < 5 seconds; SMS: < 30 seconds |
| NFR-PERF-005 | Search response time | < 500ms for employee/shift/message search |
| NFR-PERF-006 | Report generation | < 10 seconds for standard reports |
| NFR-PERF-007 | Real-time updates | WebSocket event delivery < 1 second |
| NFR-PERF-008 | Mobile app cold start | < 3 seconds on 4G connection |
| NFR-PERF-009 | Drag-and-drop interaction latency | < 100ms feedback on shift move |
| NFR-PERF-010 | Bulk operations (batch approval, schedule publish) | < 5 seconds for 100 items |

### 5.2 Security

| ID | Requirement | Details |
|----|-----------|---------|
| NFR-SEC-001 | Authentication | Bearer tokens issued by pizzasys; validated via AuthTokenStoreScopeMiddleware calling /api/v1/auth/token-verify; 3-day token expiry; Redis-cached verification (30s TTL) |
| NFR-SEC-002 | Authorization | RBAC enforcement on every API endpoint; role checked from authenticated user model |
| NFR-SEC-003 | Data encryption | TLS 1.2+ in transit; AES-256 at rest for sensitive data and documents |
| NFR-SEC-004 | OWASP Top 10 | Full compliance; input validation, injection prevention, CSRF protection |
| NFR-SEC-005 | Audit logging | All create/update/delete operations logged with user, timestamp, and IP |
| NFR-SEC-006 | Rate limiting | API rate limiting: 100 req/min per user, 1000 req/min per organization |
| NFR-SEC-007 | PII protection | Employee personal data accessible only by authorized roles; encrypted at rest |
| NFR-SEC-008 | Session management | Configurable session timeout; concurrent session limits; forced logout capability |
| NFR-SEC-009 | API key management | API keys for third-party integrations; revocable; scoped permissions |
| NFR-SEC-010 | Password policy | Password complexity rules enforced by the application; bcrypt hashing |

### 5.3 Scalability

| ID | Requirement | Details |
|----|-----------|---------|
| NFR-SCALE-001 | Horizontal scaling | Stateless API servers behind load balancer; scale to N instances |
| NFR-SCALE-002 | Database scaling | Read replicas for reporting queries; connection pooling |
| NFR-SCALE-003 | Multi-tenancy | Data isolation per organization; index optimization for tenant queries |
| NFR-SCALE-004 | Cache scaling | Redis cluster for cache; partition by organization |
| NFR-SCALE-005 | Queue scaling | Auto-scaling queue workers based on queue depth |
| NFR-SCALE-006 | File storage | S3-compatible object storage with CDN for document delivery |

### 5.4 Availability

| ID | Requirement | Target |
|----|-----------|--------|
| NFR-AVAIL-001 | Uptime SLA | 99.9% (< 8.76 hours downtime/year) |
| NFR-AVAIL-002 | Recovery time objective (RTO) | < 1 hour |
| NFR-AVAIL-003 | Recovery point objective (RPO) | < 15 minutes (database backups) |
| NFR-AVAIL-004 | Graceful degradation | Core scheduling reads available during partial outages |
| NFR-AVAIL-005 | Database backups | Automated daily backups; point-in-time recovery |
| NFR-AVAIL-006 | Health checks | /health endpoint for load balancer; dependency health monitoring |

### 5.5 Compliance

| ID | Requirement | Details |
|----|-----------|---------|
| NFR-COMP-001 | GDPR | Right to erasure, data portability, consent management, DPA support |
| NFR-COMP-002 | Data retention | Configurable retention periods; automated data purge |
| NFR-COMP-003 | Labor law tools | Configurable rules per jurisdiction for breaks, overtime, fair workweek |
| NFR-COMP-004 | Audit readiness | Comprehensive audit logs exportable for compliance review |

### 5.6 Usability

| ID | Requirement | Details |
|----|-----------|---------|
| NFR-UX-001 | Mobile-first design | Primary UX optimized for mobile use (employee-facing features) |
| NFR-UX-002 | Accessibility | WCAG 2.1 AA compliance for web application |
| NFR-UX-003 | Keyboard navigation | Full schedule management via keyboard (web) |
| NFR-UX-004 | Internationalization | Support for multiple languages (framework-ready; English MVP) |
| NFR-UX-005 | Responsive design | Web dashboard responsive from 320px to 2560px+ |
| NFR-UX-006 | Browser support | Chrome, Firefox, Safari, Edge (latest 2 versions) |
| NFR-UX-007 | Progressive disclosure | Simplify UI for common tasks; advanced features accessible but not overwhelming |

### 5.7 Maintainability

| ID | Requirement | Details |
|----|-----------|---------|
| NFR-MAINT-001 | API versioning | URL-based versioning (/api/v1/); backward compatibility for 2 major versions |
| NFR-MAINT-002 | Code quality | PSR-12 coding standard (PHP); ESLint/Prettier (JavaScript); lint rules enforced in CI |
| NFR-MAINT-003 | Test coverage | Minimum 80% unit test coverage; integration tests for all API endpoints |
| NFR-MAINT-004 | Documentation | API docs auto-generated from OpenAPI; README for each service |
| NFR-MAINT-005 | Environment parity | Development, staging, production environments identical in architecture |
| NFR-MAINT-006 | Dependency management | Automated dependency vulnerability scanning; monthly update cycle |

---

## 6. Data Model Overview

### 6.1 Core Entities

| Entity | Description | Key Attributes |
|--------|-----------|---------------|
| **Organization** | Top-level tenant / company | id, name, slug, timezone, settings_json, plan_tier, created_at |
| **Location** | Physical work location within an organization | id, org_id, name, address, lat, lng, timezone, geofence_radius, settings_json |
| **Position** | Job role/position (e.g., Server, Bartender) | id, org_id, name, color, default_wage, skills_json |
| **Employee** | A user within the scheduling system | id, org_id, external_auth_id, hiring_system_id, first_name, last_name, email, phone, avatar_url, pay_type (hourly/salary), hourly_wage, status (active/inactive), hire_date, employment_type (PT/FT), tax_classification (W2/1099), desired_weekly_hours, safety_score, tenure_milestone, uniform_issued, uniform_count, dob, family_status, has_car, is_new_team_member |
| **EmployeeLocation** | Many-to-many: employee ↔ location | id, employee_id, location_id, is_primary |
| **EmployeePosition** | Many-to-many: employee ↔ position, with optional wage override | id, employee_id, position_id, wage_override |
| **Schedule** | A named scheduling period (typically a week) | id, org_id, location_id, week_start_date, status (draft/published), published_at, published_by |
| **Shift** | A single scheduled work period | id, schedule_id, employee_id (nullable for available shifts), position_id, location_id, start_at, end_at, is_available, status (scheduled/clocked_in/completed/no_show), notes, color, tags_json |
| **ShiftTemplate** | Reusable shift configuration | id, org_id, name, start_time, end_time, position_id, location_id, break_config_json, tasks_json |
| **ScheduleTemplate** | Reusable weekly schedule configuration | id, org_id, name, shifts_json (array of shift templates mapped to days) |
| **ShiftSwapRequest** | Swap request between two employees | id, requester_shift_id, target_shift_id, requester_id, target_id, status (pending_target/pending_manager/approved/denied), manager_id, resolved_at |
| **TimeEntry** | A clock-in/out record | id, employee_id, shift_id, location_id, clock_in_at, clock_out_at, clock_in_lat, clock_in_lng, clock_out_lat, clock_out_lng, clock_in_method (mobile/kiosk/manual), is_auto_clock_out, total_hours, overtime_hours, status (active/completed/approved) |
| **BreakEntry** | A break within a time entry | id, time_entry_id, break_start_at, break_end_at, break_type (meal/rest), is_paid, duration_minutes, attestation (taken/missed/null) |
| **LeaveType** | Configurable leave categories | id, org_id, name, is_paid, color, accrual_rate, accrual_period, max_balance, carryover_max |
| **LeaveRequest** | Employee time-off request | id, employee_id, leave_type_id, start_date, end_date, notes, status (pending/approved/denied), reviewer_id, reviewed_at, review_notes |
| **PTOBalance** | Employee PTO balance per leave type | id, employee_id, leave_type_id, balance_hours, accrued_hours, used_hours, year |
| **Unavailability** | Employee unavailability window | id, employee_id, start_at, end_at, is_recurring, recurrence_rule (e.g., RRULE), notes, status (active/inactive) |
| **DayPart** | Named time segment of a day | id, org_id, name, start_time, end_time |
| **Tag** | Custom label for shifts | id, org_id, name, color |
| **Conversation** | A messaging conversation (private or group) | id, org_id, type (private/group), name (for groups), created_by |
| **ConversationMember** | Participants in a conversation | id, conversation_id, employee_id, joined_at, is_muted, last_read_at |
| **Message** | A single message within a conversation | id, conversation_id, sender_id, body, type (text/image/file), media_url, created_at, updated_at |
| **NewsfeedPage** | A topic-specific newsfeed channel | id, org_id, name, description, target_type (org/location/position), target_id, posting_permission, viewing_permission |
| **NewsfeedPost** | A post on a newsfeed page | id, page_id, author_id, title, body, media_urls_json, is_pinned, created_at |
| **NewsfeedComment** | Comment on a newsfeed post | id, post_id, author_id, body, created_at |
| **Announcement** | Urgent organization announcement | id, org_id, title, body, target_type, target_id, media_urls_json, created_by, expires_at, is_active |
| **AnnouncementRead** | Read tracking per announcement | id, announcement_id, employee_id, read_at |
| **Task** | An assigned work task (instance) | id, shift_id, employee_id, template_id, name, description, due_at, status (pending/in_progress/completed), completed_at |
| **TaskItem** | Checklist item within a task | id, task_id, title, sort_order, is_completed, completed_at, completed_by |
| **TaskTemplate** | Reusable task configuration | id, org_id, name, description, items_json |
| **Document** | Employee document | id, employee_id, name, type, file_path, file_size, mime_type, expires_at, uploaded_by, visibility, created_at |
| **Geofence** | Location-based clock-in boundary | id, location_id, lat, lng, radius_meters, ip_whitelist_json |
| **Budget** | Labor budget configuration | id, org_id, location_id, period_type (daily/weekly), amount, effective_from, effective_to |
| **Holiday** | Organization holiday definition | id, org_id, name, date, is_recurring_annual, pay_multiplier, location_ids_json |
| **OvertimeRule** | Overtime calculation rule | id, org_id, location_id, weekly_threshold_hours, daily_threshold_hours, rate_multiplier, double_time_threshold, double_time_multiplier |
| **BreakRule** | Mandatory break configuration | id, org_id, location_id, min_shift_hours, break_type, break_duration_minutes, is_paid |
| **Notification** | System notification record | id, recipient_id, type, title, body, data_json, channel (push/sms/email/in_app), status (pending/sent/read), sent_at, read_at |
| **NotificationPreference** | User notification preferences | id, employee_id, notification_type, push_enabled, sms_enabled, email_enabled |
| **AuditLog** | Immutable audit trail | id, org_id, actor_id, action, entity_type, entity_id, old_values_json, new_values_json, ip_address, created_at |
| **IntegrationConfig** | External integration configuration | id, org_id, provider (gusto/adp/calendar/etc.), config_json (encrypted), status, last_sync_at |
| **Revenue** | Revenue data (manual entry or integration) | id, org_id, location_id, date, amount, source (integration/manual), provider |
| **Station** | Kitchen station or FOH work area | id, location_id, name, type (foh/boh), display_order, is_active |
| **Section** | Group of tables assigned to a server | id, location_id, name, table_count, capacity, is_active |
| **EmployeeCertification** | Food safety and other certifications | id, employee_id, certification_type, issued_date, expiry_date, document_url, verified_by, status (active/expired/pending) |
| **SideWorkTemplate** | Configurable side work task list per role | id, location_id, role, shift_type (open/mid/close), tasks_json |
| **SideWorkAssignment** | Assigned side work instance | id, shift_id, employee_id, template_id, completed_at, verified_by |
| **TipPoolGroup** | Tip pool configuration per location | id, location_id, name, eligible_positions, distribution_method |
| **PeakHourRule** | Minimum staffing during peak periods | id, location_id, day_of_week, start_time, end_time, min_foh_staff, min_boh_staff, min_per_station |
| **TrainingRecord** | Employee training progress per position/station | id, employee_id, position, station_id, trainer_id, started_at, completed_at, status (in_progress/completed), notes |
| **ShiftType** | Named shift type definition (e.g., X1=Opening, X2=Lunch) | id, org_id, code, name, component_codes_json, mapped_day_part_ids_json, display_order, color |
| **CrossTrainingEntry** | Station-by-employee proficiency record | id, employee_id, station_id, proficiency_level (1–5), assessed_by, assessed_at, notes |
| **EmployeeRecognition** | Recognition/action letter entry per employee | id, employee_id, type_code, type_name, date, notes, created_by, voided_at, void_reason |
| **AvailabilityPreference** | Structured availability preference per employee | id, employee_id, code (OA/AM/PM/SS/custom), notes, effective_from, effective_to |

### 6.2 Key Relationships

```
Organization ──< Location ──< Geofence
Organization ──< Position
Organization ──< Employee (via EmployeeLocation, EmployeePosition)
Organization ──< DayPart, Tag, Holiday, OvertimeRule, BreakRule, Budget
Organization ──< LeaveType ──< PTOBalance (per Employee)
Organization ──< NewsfeedPage ──< NewsfeedPost ──< NewsfeedComment
Organization ──< Announcement ──< AnnouncementRead

Location ──< Schedule ──< Shift
Shift ──> Employee (nullable), Position, Location
Shift ──< Task ──< TaskItem
Shift ──< TimeEntry ──< BreakEntry
Shift ──< ShiftSwapRequest

Employee ──< TimeEntry, LeaveRequest, Unavailability, Document, Notification
Employee ──< ConversationMember ──> Conversation ──< Message
Employee ──< PTOBalance (per LeaveType)
Employee ──< EmployeeCertification, TrainingRecord, SideWorkAssignment
Employee ──< CrossTrainingEntry ──> Station
Employee ──< EmployeeRecognition
Employee ──< AvailabilityPreference

Location ──< Station, Section, PeakHourRule, TipPoolGroup, SideWorkTemplate

ShiftTemplate, ScheduleTemplate, TaskTemplate (reusable org-scoped configs)
Organization ──< ShiftType
```

---

## 7. Integration Requirements

### 7.1 Authentication (via pizzasys — Central Auth Service)

The scheduling system delegates all authentication to **pizzasys** (RnD-Experts-Team/pizzasys), the central auth service. The scheduling service is a **consumer service** following the sensors-app pattern — it does NOT manage users, passwords, or tokens directly.

| Aspect | Specification |
|--------|--------------|
| **Auth Service** | pizzasys — central auth service managing users, roles, permissions, and Sanctum tokens |
| **Consumer Pattern** | Scheduling follows the sensors-app integration pattern (AuthTokenStoreScopeMiddleware) |
| **Login Flow** | Clients (frontend/mobile) call pizzasys `POST /api/v1/auth/login` directly to obtain a Bearer token |
| **Login Request** | `{ email, password, client_type: 'web'\|'mobile', device: { device_id, platform, model, os_version, app_version }, fcm_token }` |
| **Token Format** | Sanctum personal access token (Bearer token); 3-day default expiry; managed by pizzasys |
| **Token Validation** | Scheduling validates tokens via `AuthTokenStoreScopeMiddleware` calling pizzasys `POST /api/v1/auth/token-verify` |
| **Verify Request** | `{ service, token, method, path, route_name, store_context }` — sent with ServiceClient Bearer auth |
| **Verify Response** | `{ active, roles, permissions, user, ext: { authorized } }` — scheduling enforces `active=true` AND `ext.authorized=true` |
| **Service-to-Service** | Scheduling registers as a `ServiceClient` in pizzasys; uses hashed service token for /token-verify calls |
| **Role Management** | Roles and permissions managed in pizzasys (Spatie Laravel Permission); returned in token-verify response; enforced locally via policies |
| **Store Scoping** | Multi-tenant store-based role assignments managed in pizzasys (UserRoleStore pivot) |
| **User Provisioning** | Users created in pizzasys; employee records synced to scheduling via NATS hiring events |
| **Password Reset** | Handled by pizzasys OTP flow: `POST /auth/forgot-password` → OTP email → `POST /auth/reset-otp-verify` → `POST /auth/reset-password` |
| **Token Refresh** | pizzasys `POST /auth/refresh-token` revokes all tokens and issues new one (3-day expiry) |
| **Caching** | Token verification results cached in Redis (30s TTL) to reduce pizzasys load |
| **Correlation** | X-Correlation-Id header propagated across all service calls for request tracing |

### 7.2 NATS Messaging — Hiring System Sync

| Aspect | Specification |
|--------|--------------|
| **Message Broker** | NATS (JetStream for persistence) |
| **Subject Hierarchy** | `hiring.employee.created`, `hiring.employee.updated`, `hiring.employee.deactivated`, `hiring.employee.role_changed`, `hiring.employee.location_assigned` |
| **Payload Format** | JSON with versioned schemas |
| **Consumer Pattern** | Queue group consumer for scaling; exactly-once processing |
| **Error Handling** | Dead letter queue for failed messages; 3 retry attempts with exponential backoff |
| **Idempotency** | Each event has a unique event_id; deduplicated on processing |
| **Data Mapping** | Hiring employee fields → scheduling Employee entity (name, email, phone, position, location, status) |
| **Initial Sync** | Bulk import endpoint for initial data load from hiring system |
| **Direction** | Primary: Hiring → Scheduling. Optional: Scheduling → Hiring (status updates) |

#### Employee Data Mapping (Hiring → Scheduling)

| Hiring Field | Scheduling Field | Notes |
|-------------|-----------------|-------|
| id | hiring_system_id | External reference ID |
| full_name | first_name, last_name | Split on space |
| email | email | Unique constraint |
| phone_number | phone | Formatted E.164 |
| position | position_id | Lookup/create Position by name |
| location | location_id | Lookup Location by name/ID |
| hourly_rate | hourly_wage | If provided |
| hire_date | hire_date | Date format |
| status | status | Map: active/terminated → active/inactive |

### 7.3 Calendar Sync

| Aspect | Specification |
|--------|--------------|
| **Protocol** | iCalendar (RFC 5545) |
| **Method** | Published iCal feed URL per employee (read-only subscription) |
| **Supported** | Google Calendar, Apple Calendar, Outlook, any iCal-compatible |
| **Updates** | Schedule changes reflected on next calendar refresh (depends on client polling) |
| **Security** | Feed URLs contain unique, revocable token per employee |

### 7.4 Payroll System Integration (Future Phase)

| Aspect | Specification |
|--------|--------------|
| **Gusto** | API integration for employee import and approved timesheet export (future phase) |
| **ADP** | API integration for employee and timesheet data sync (future phase) |
| **Generic** | CSV export with configurable column mapping |
| **Data Exposed** | Employee ID, regular hours, overtime hours, premium hours, total hours, wages via API endpoints |

---

## 8. Notification System Requirements

### 8.1 Notification Types

| ID | Event | Trigger | Channels | Recipients |
|----|-------|---------|----------|------------|
| NOTIF-001 | Schedule Published | Manager publishes week schedule | Push, In-App | All scheduled employees |
| NOTIF-002 | Schedule Updated | Shift modified on published schedule | Push, In-App | Affected employee(s) |
| NOTIF-003 | Shift Reminder | Configurable time before shift start | Push, SMS (opt-in) | Scheduled employee |
| NOTIF-004 | Shift Swap Request Received | Employee A requests swap with Employee B | Push, In-App | Employee B |
| NOTIF-005 | Shift Swap Accepted | Employee B accepts swap | Push, In-App | Employee A + Manager |
| NOTIF-006 | Shift Swap Decision | Manager approves/denies swap | Push, In-App | Both employees |
| NOTIF-007 | Time-Off Request Submitted | Employee submits time-off request | Push, In-App | Manager(s) |
| NOTIF-008 | Time-Off Decision | Manager approves/denies time-off | Push, In-App | Employee |
| NOTIF-009 | Available Shift Posted | Manager creates available shift | Push, In-App | Qualified employees |
| NOTIF-010 | Available Shift Claimed | Employee applies for available shift | Push, In-App | Manager |
| NOTIF-011 | New Private Message | User sends private message | Push, In-App | Recipient |
| NOTIF-012 | New Group Message | User sends group message | Push, In-App | Group members |
| NOTIF-013 | New Announcement | Announcement created | Push, In-App | Targeted users |
| NOTIF-014 | Newsfeed Post | New post on newsfeed page | In-App | Page subscribers |
| NOTIF-015 | Clock-In Reminder | Near shift start, employee not clocked in | Push | Employee |
| NOTIF-016 | Clock-Out Reminder | Near shift end, employee still clocked in | Push | Employee |
| NOTIF-017 | Break Reminder (Start) | Time for scheduled break | Push | Clocked-in employee |
| NOTIF-018 | Break Reminder (End) | Break ending soon | Push | Employee on break |
| NOTIF-019 | Late Arrival Alert | Employee clocks in late | Push, In-App | Manager |
| NOTIF-020 | No-Show Alert | Employee doesn't clock in within window | Push, In-App | Manager |
| NOTIF-021 | Auto Clock-Out | System auto-clocked out employee | Push, In-App | Employee + Manager |
| NOTIF-022 | Overtime Warning | Employee approaching overtime threshold | Push, In-App | Manager (+ Employee opt-in) |
| NOTIF-023 | Budget Exceeded | Schedule exceeds location budget | In-App | Manager |
| NOTIF-024 | Document Expiring | Employee document nearing expiration | Push, In-App, Email | Manager + Employee |
| NOTIF-025 | Task Assigned | New task assigned to shift | Push, In-App | Employee |
| NOTIF-026 | Timesheet Pending | Timesheets ready for approval | Push, In-App | Manager |
| NOTIF-027 | Timesheet Approved | Manager approves timesheet | In-App | Employee |
| NOTIF-028 | PTO Balance Low | PTO balance approaching zero | In-App | Employee |
| NOTIF-029 | Engagement Pulse | End-of-shift sentiment survey | Push | Employee (at clock-out) |
| NOTIF-030 | System Maintenance | Planned downtime notification | Push, Email, In-App | All users |
| NOTIF-031 | Integration Error | External integration failure | Email, In-App | Admin |
| NOTIF-032 | Geofence Violation | Clock-in attempted outside geofence | In-App | Employee (+ Manager) |
| NOTIF-033 | Sick Call-Out | Employee reports sick | Push, In-App | Manager |
| NOTIF-034 | Certification Expiring | Employee certification approaching expiration | Push, In-App, Email | Employee + Manager |
| NOTIF-035 | Certification Expired | Employee certification has expired | Push, In-App, Email | Employee + Manager |
| NOTIF-036 | Peak Coverage Warning | Peak hour understaffed during scheduling | In-App | Manager |
| NOTIF-037 | Station Unstaffed Alert | Required station has no assigned employee | In-App | Manager |
| NOTIF-038 | Training Completion | Employee completes training for a position/station | In-App | Manager |
| NOTIF-039 | Side Work Incomplete | Side work not completed by shift end | Push, In-App | Manager |
| NOTIF-040 | Seasonal Staff Expiring | Seasonal employee contract ending soon | In-App, Email | Manager |

### 8.2 Notification Preferences

- Each user can configure per-notification-type: push ON/OFF, SMS ON/OFF, email ON/OFF
- Organization admin can set default notification settings
- Critical notifications (schedule published, shift swap decisions) cannot be fully disabled (at least in-app)
- Quiet hours: employees can set do-not-disturb time ranges (non-critical notifications deferred)

### 8.3 Notification Architecture

- **Dispatch**: Async via queue (Laravel Jobs)
- **Push**: Firebase Cloud Messaging (FCM) for iOS and Android
- **SMS**: Configurable SMS gateway (Twilio, Vonage, etc.)
- **Email**: SMTP / transactional email service (SendGrid, SES, etc.)
- **In-App**: WebSocket for real-time; stored in Notification table for history
- **Templating**: Notification templates with variable substitution (employee name, shift time, etc.)
- **Batching**: Group multiple notifications into digest for non-urgent events (configurable)

---

## 9. Automation & Business Rules

### 9.1 Scheduling Conflict Detection Rules

| Rule | Type | Behavior |
|------|------|----------|
| Double booking | Hard block | Cannot schedule employee for overlapping shifts |
| Overtime threshold | Soft warning | Warning when weekly hours exceed threshold; overridable |
| Unavailability conflict | Soft warning | Warning when scheduling during unavailable time; overridable with confirmation |
| Time-off conflict | Soft warning | Warning when scheduling during approved time off; overridable |
| Qualification mismatch | Hard block | Cannot assign employee to position they're not qualified for |
| Budget exceeded | Soft warning | Warning when shift pushes labor cost over budget; overridable |
| Clopening detected | Soft warning | Warning when rest hours between shifts < minimum; overridable |
| Max shift duration | Hard block | Cannot create shift exceeding configured maximum hours |
| Max weekly hours | Soft warning | Warning when total weekly hours exceed configured max |

### 9.2 Overtime Calculation Rules

```
Weekly Overtime:
  IF employee.total_weekly_hours > overtime_rule.weekly_threshold
  THEN excess_hours = total - threshold
  overtime_pay = excess_hours × wage × overtime_rate_multiplier

Daily Overtime:
  IF employee.daily_hours > overtime_rule.daily_threshold
  THEN excess_hours = daily - threshold
  overtime_pay = excess_hours × wage × overtime_rate_multiplier

Double Time:
  IF employee.total_weekly_hours > overtime_rule.double_time_threshold
  THEN excess_hours = total - double_time_threshold
  double_time_pay = excess_hours × wage × double_time_multiplier
```

### 9.3 Break Enforcement Rules

```
Automatic Break Assignment:
  FOR each new shift:
    FOR each break_rule matching (shift.location, shift.duration):
      IF shift.duration > break_rule.min_shift_hours:
        INSERT break with type=break_rule.break_type, duration=break_rule.break_duration_minutes

Break Attestation (at clock-out):
  IF location.break_attestation_enabled:
    PROMPT employee: "Did you take all scheduled breaks?"
    IF missed:
      RECORD missed break event
      IF location.missed_break_premium_pay_enabled:
        CALCULATE premium_pay = missed_break_duration × wage × premium_rate
```

### 9.4 Geofencing Rules

```
Clock-In Geofence Check:
  IF location.geofence_enabled:
    IF clock_in.method == 'mobile':
      distance = haversine(clock_in.lat, clock_in.lng, geofence.lat, geofence.lng)
      IF distance > geofence.radius_meters:
        IF clock_in.ip NOT IN geofence.ip_whitelist:
          REJECT clock-in with "You are outside the work area"
    ELIF clock_in.method == 'kiosk':
      ALLOW (kiosk is at location)
```

### 9.5 Auto Clock-Out Rules

```
Auto Clock-Out by Shift End:
  SCHEDULE job at shift.end_at + auto_clock_out_buffer:
    IF employee.current_time_entry.is_active:
      CLOSE time_entry with clock_out_at = shift.end_at
      MARK as is_auto_clock_out = true
      NOTIFY employee and manager

Auto Clock-Out by Max Hours:
  SCHEDULE recurring check:
    IF time_entry.duration > organization.max_clock_in_hours (e.g., 14 hours):
      CLOSE time_entry with clock_out_at = clock_in_at + max_hours
      MARK as is_auto_clock_out = true
      NOTIFY employee and manager
```

### 9.6 Early Clock-In Prevention

```
Clock-In Time Check:
  IF organization.early_clock_in_prevention_enabled:
    earliest_allowed = shift.start_at - organization.early_clock_in_window
    IF current_time < earliest_allowed:
      REJECT clock-in: "Your shift starts at {shift.start_at}. You can clock in starting at {earliest_allowed}"
```

### 9.7 Shift Offer / Available Shift Rules

```
Employee Applies for Available Shift:
  VALIDATE:
    - Employee has the required position qualification
    - Employee does not have a conflicting shift for the same time
    - Employee is not unavailable for that time
    - Employee has not exceeded max weekly hours (if applicable)
    - Slot limit not reached (if shift has max applicants)
  IF all valid:
    CREATE application
    IF auto_assign:
      ASSIGN to first valid applicant
    ELSE:
      NOTIFY manager of new applicant
```

### 9.8 NATS Employee Sync Rules

```
On hiring.employee.created:
  CREATE Employee record with mapped fields
  ASSIGN to location(s) and position(s) from event data
  NOTIFY admin of new employee sync

On hiring.employee.updated:
  UPDATE Employee record with changed fields
  IF location changed: UPDATE EmployeeLocation associations
  IF position changed: UPDATE EmployeePosition associations

On hiring.employee.deactivated:
  SET employee.status = 'inactive'
  REMOVE from future unpublished schedules
  NOTIFY manager(s) of deactivation
```

---

## 10. Assumptions & Constraints

### 10.1 Assumptions

| # | Assumption |
|---|-----------|
| A1 | The scheduling system is a greenfield microservice — no existing scheduling code to migrate |
| A2 | Authentication is handled by pizzasys (central auth service); the scheduling service validates tokens via AuthTokenStoreScopeMiddleware |
| A3 | User registration, password management, and session lifecycle are managed by pizzasys; the scheduling service is a consumer |
| A4 | NATS messaging infrastructure is operational; hiring system publishes employee lifecycle events |
| A5 | Next.js dashboard exists with established routing, layout, authentication integration, and design system |
| A6 | Flutter mobile app may not exist yet — mobile scope document should support greenfield development |
| A7 | Multi-role employees are supported (employee can hold multiple positions with different wage rates) |
| A8 | The system will follow a phased rollout: MVP → Phase 2 → Phase 3 |
| A9 | All organizations start with equal feature access (no tiered pricing in our system — features are gated by phase) |
| A10 | English is the primary language for MVP; i18n framework should be in place for future localization |
| A11 | SMS delivery relies on a third-party gateway (Twilio, etc.) — costs borne by the organization |
| A12 | File storage uses S3-compatible object storage provided by the infrastructure team |

### 10.2 Constraints

| # | Constraint |
|---|-----------|
| C1 | Backend must be Laravel (PHP) — non-negotiable technology choice |
| C2 | Frontend must be Next.js (React) and integrated into the existing dashboard |
| C3 | Mobile must be Flutter (Dart) — cross-platform for iOS and Android |
| C4 | Inter-service communication for hiring sync must use NATS |
| C5 | Authentication is delegated to pizzasys (external auth service) — the scheduling service must NOT manage users, passwords, or tokens directly |
| C6 | No code changes to the Hiring system (consume their NATS contracts as-is) |
| C7 | Mobile app implementation is deferred to a later phase but must share the same API and design system |
| C8 | API must be RESTful (not GraphQL) for consistency with existing ecosystem |

### 10.3 Open Questions

| # | Question | Impact | Status |
|---|---------|--------|--------|
| Q1 | pizzasys integration: service client token rotation policy, token-verify cache TTL tuning, fallback behavior if pizzasys is unreachable? | Auth integration | Open |
| Q2 | NATS subject naming: are topics predefined by the hiring team, or do we define jointly? | Event schema design | Open |
| Q3 | Existing Next.js dashboard: routing pattern, design system (Tailwind? MUI?), state management library? | Frontend scope | Open |
| Q4 | Existing Flutter codebase: any existing app to integrate with, or greenfield? Architecture pattern? | Mobile scope | Open |
| Q5 | Multi-role employees: should the system support wage differentiation per position per employee? | Data model, labor cost | Assumed YES |
| Q6 | Tip pool calculation rules: per-shift, per-day, or per-pay-period distribution? | Tip pool feature design | Open |
| Q7 | Notification channels: is SMS in scope for MVP, or only push + in-app? | Notification architecture | Open |
| Q8 | Legal/compliance: which specific jurisdictions' labor laws must be supported at launch? | Compliance engine design | Open |
| Q9 | Food safety certifications: which are mandatory vs optional per jurisdiction? | Certification tracking | Open |
| Q10 | Peak hour staffing rules: auto-enforce minimums or advisory-only? | Scheduling UX | Open |

---

## 11. Appendices

### 11.1 Glossary

| Term | Definition |
|------|-----------|
| Scheduling | The process of assigning employees to shifts/time periods |
| Shift | A defined work period (start time, end time, position, location) |
| Available Shift | An unassigned shift posted for employees to claim |
| Schedule Template | A reusable full-week schedule configuration |
| Shift Template | A reusable single-shift configuration |
| Time Entry | A record of actual clock-in and clock-out times |
| Timesheet | A summary of time entries for a pay period |
| Geofence | A virtual geographic boundary around a work location |
| Day Part | A named time segment of a day (e.g., morning, lunch, dinner) |
| Clopening | Working a closing shift followed immediately by an opening shift |
| Fair Workweek | Legislation requiring predictive scheduling and advance notice to employees |
| Pulse Survey | A brief end-of-shift employee sentiment check |
| Dead Letter Queue | A queue for messages that failed processing after max retry attempts |
| Tenant | An organization using the system (multi-tenancy context) |
| FOH | Front of House — customer-facing restaurant areas |
| BOH | Back of House — kitchen, prep, and storage areas |
| Station | A specific work area (grill, sauté, salad, etc.) |
| Section | A group of tables assigned to a server |
| Side Work | Pre/post-shift tasks (rolling silverware, restocking, cleaning) |
| Cover | One guest served; used for labor forecasting |
| Turn | Complete table cycle (seat → serve → clear → reset) |
| 86'd | Item unavailable; may affect staffing needs |
| Double | Working two consecutive shifts (lunch + dinner) |
| Split Shift | A shift with an unpaid break in the middle |
| Tip Pool | Shared gratuity arrangement affecting scheduling preferences |
| Food Handler Certificate | Required certification for food service workers |

### 11.2 Competitor Feature Gap Analysis

| Feature | 7shifts | HotSchedules/Fourth | Homebase | Restaurant365 | Our System (Target Phase) |
|---------|---------|-------------------|----------|--------------|--------------------------|
| Drag-and-Drop Scheduling | ✅ | ✅ | ✅ | ✅ | MVP |
| Shift Templates | ✅ | ✅ | ✅ | ✅ | MVP |
| Schedule Templates | ✅ | ✅ | ✅ | ✅ | MVP |
| Shift Swaps | ✅ | ✅ | ✅ | ✅ | MVP |
| Available Shifts | ✅ | ✅ | ✅ | ❌ | MVP |
| Time-Off Requests | ✅ | ✅ | ✅ | ✅ | MVP |
| Unavailability | ✅ | ✅ | ✅ | ✅ | MVP |
| Private Messaging | ✅ | ✅ | ✅ | ❌ | MVP |
| Group Messaging | ✅ | ✅ | ✅ | ❌ | P2 |
| Newsfeed / Announcements | ✅ | ✅ | ❌ | ❌ | MVP |
| Mobile Time Clock | ✅ | ✅ | ✅ | ✅ | P2 |
| Kiosk Time Clock | ✅ | ✅ | ✅ | ✅ | P2 |
| Geofencing | ✅ | ✅ | ✅ | ❌ | P2 |
| Timesheets | ✅ | ✅ | ✅ | ✅ | P2 |
| Labor Cost Management | ✅ | ✅ | ✅ | ✅ | P2 |
| Overtime Tracking | ✅ | ✅ | ✅ | ✅ | P2 |
| Budgeting | ✅ | ✅ | ❌ | ✅ | P2 |
| Break Compliance | ✅ | ✅ | ✅ | ✅ | MVP |
| Calendar Sync | ✅ | ✅ | ❌ | ❌ | P2 |
| PTO Management | ✅ | ✅ | ✅ | ❌ | P3 |
| Labor Cost Reports | ✅ | ✅ | ✅ | ✅ | P3 |
| Attendance Reports | ✅ | ✅ | ✅ | ✅ | P3 |
| **Station/Section Management** | ✅ | ✅ | ❌ | ❌ | **MVP** |
| **Side Work Assignment** | ❌ | ❌ | ❌ | ❌ | **MVP** |
| **Food Safety Cert Tracking** | ✅ | ✅ | ❌ | ❌ | **MVP** |
| **Peak Hour Staffing Rules** | ✅ | ✅ | ❌ | ✅ | **MVP** |
| **Tip Pool Tracking** | ✅ | ❌ | ❌ | ❌ | **P2** |
| **Split Shift Support** | ✅ | ✅ | ❌ | ❌ | **P2** |
| **Training/Onboarding Shifts** | ❌ | ❌ | ❌ | ❌ | **P2** |
| **Seasonal Staffing** | ❌ | ✅ | ❌ | ❌ | **P2** |
| **AI Auto Scheduling** | ✅ | ✅ | ❌ | ❌ | **P3** |
| **Demand Forecasting** | ✅ | ✅ | ❌ | ✅ | **P3** |
| **Fair Workweek Compliance** | ✅ | ✅ | ❌ | ❌ | **P3** |

### 11.3 Feature-to-Phase Summary

#### MVP (Phase 1) — Core Scheduling, Communication & Restaurant Essentials
- FR-SCHED-001 through FR-SCHED-011, FR-SCHED-014 through FR-SCHED-017
- FR-BREAK-001
- FR-COMM-001, FR-COMM-003, FR-COMM-004
- FR-PTO-001
- FR-TASK-001, FR-TASK-002
- FR-COMP-001
- FR-REST-001, FR-REST-002, FR-REST-003, FR-REST-004
- FR-MOB-001, FR-MOB-003 through FR-MOB-009

#### Phase 2 — Time Tracking, Labor Costs, Documents & Restaurant Advanced
- FR-SCHED-012, FR-SCHED-013
- FR-TIME-001 through FR-TIME-008
- FR-BREAK-002, FR-BREAK-003
- FR-COMM-002, FR-COMM-005
- FR-LABOR-001 through FR-LABOR-005
- FR-COMP-002, FR-COMP-003, FR-COMP-004
- FR-DOC-001 through FR-DOC-003
- FR-REST-005, FR-REST-006, FR-REST-007, FR-REST-008
- FR-INT-005, FR-INT-006
- FR-MOB-002, FR-MOB-010, FR-MOB-011, FR-MOB-012

#### Phase 3 — Advanced Features & Integrations
- FR-SCHED-005
- FR-TIME-009 through FR-TIME-013
- FR-BREAK-004
- FR-COMM-006
- FR-LABOR-006 through FR-LABOR-008
- FR-REPORT-001 through FR-REPORT-004
- FR-PTO-002
- FR-INT-003
- FR-AI-001 through FR-AI-005

### 11.4 Research Source Reference

Full feature research data, competitor analysis, pricing tier analysis, UI/UX patterns, and notification type catalog available in:
`docs/plan/sched-2026-001/research_findings_sling_features.yaml`

---

*End of Software Requirements Specification*
*Document Version 2.0 — March 23, 2026*
