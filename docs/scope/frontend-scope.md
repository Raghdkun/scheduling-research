# Frontend Scope Document
# Restaurant Shift Scheduling System — Next.js Dashboard

**Version:** 2.1  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-002, sched-2026-004  

---

## Table of Contents

1. [Overview](#1-overview)
2. [Technology Stack](#2-technology-stack)
3. [Authentication Pages](#3-authentication-pages)
4. [Page & Route Architecture](#4-page--route-architecture)
5. [Component Architecture](#5-component-architecture)
6. [Restaurant-Specific Components](#6-restaurant-specific-components)
7. [State Management](#7-state-management)
8. [API Integration Layer](#8-api-integration-layer)
9. [Real-Time / WebSocket Integration](#9-real-time--websocket-integration)
10. [Drag-and-Drop Scheduling UI](#10-drag-and-drop-scheduling-ui)
11. [View Modes & Layouts](#11-view-modes--layouts)
12. [Forms & Validation](#12-forms--validation)
13. [Notification UI](#13-notification-ui)
14. [Messaging & Communication UI](#14-messaging--communication-ui)
15. [Time Tracking & Timesheets UI](#15-time-tracking--timesheets-ui)
16. [Reports & Exports UI](#16-reports--exports-ui)
17. [Accessibility](#17-accessibility)
18. [Performance Optimization](#18-performance-optimization)
19. [Traceability Matrix](#19-traceability-matrix)

---

## 1. Overview

The Restaurant Shift Scheduling System is a **standalone Next.js application** purpose-built for restaurant operations. It provides shift scheduling, FOH/BOH floor management, kitchen station assignments, server section mapping, food safety certification tracking, side work management, and labor cost reporting.

### 1.1 Application Model

Authentication is handled by **pizzasys** (central auth service). The frontend calls the pizzasys `/api/v1/auth/login` API to obtain a Bearer token, then includes it in all scheduling API requests. The scheduling backend validates tokens via `AuthTokenStoreScopeMiddleware`.

- **Auth**: Bearer token from pizzasys `/auth/login`; stored in memory/httpOnly cookie; sent to scheduling API via `Authorization: Bearer {token}`
- **Theme**: Custom design system / component library (Radix UI / shadcn/ui)
- **Routing**: Next.js App Router with route groups for auth, scheduling, and admin

### 1.2 Sidebar Navigation

```
Scheduling
├── Week View
├── Day View
├── Floor View (FOH/BOH)
├── Stations
├── Sections
├── Shift Types              ← NEW (FR-EXCEL-003)
├── Coverage Chart            ← NEW (FR-EXCEL-016)
├── Open Shifts
└── Templates

Time Tracking
├── Clock In/Out
├── Timesheets
└── Breaks

Team
├── Employees
├── Training
├── Cross-Training            ← NEW (FR-EXCEL-004)
├── Recognition               ← NEW (FR-EXCEL-010)
├── Certifications
└── Availability

Communication
├── Messages
├── Newsfeed
└── Announcements

Tasks
├── Task Board
└── Side Work

Reports
├── Labor Cost
├── Attendance
├── Overtime
├── Coverage Analysis
└── Hours Variance            ← NEW (FR-EXCEL-006)

Settings
├── Locations
├── Positions & Roles
├── Shift Types               ← NEW (FR-EXCEL-003)
├── Operating Hours           ← NEW (FR-EXCEL-015)
├── Peak Hour Rules
├── Tip Pools
├── Integrations
└── Notifications
```

---

## 2. Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | Next.js (App Router) | 14+ |
| Language | TypeScript | 5+ |
| UI Library | Existing dashboard component library (e.g., Radix UI / shadcn/ui) | — |
| State Management | React Query (TanStack Query) for server state + Zustand for client state | v5 / v4 |
| Forms | React Hook Form + Zod | — |
| Drag & Drop | dnd-kit | v6+ |
| Date Handling | date-fns or dayjs (match existing) | — |
| WebSocket | Laravel Echo (pusher-js) | — |
| Charts | Recharts or Chart.js (match existing) | — |
| Calendar | FullCalendar React or custom grid | — |
| Rich Text | TipTap (for newsfeed, messaging) | — |
| File Upload | react-dropzone | — |
| PDF Export | Client-side: jsPDF; primarily server-side via API | — |

---

## 3. Authentication Pages

Authentication is handled by **pizzasys** (central auth service). The frontend renders a login form but authenticates against the pizzasys API, not the scheduling backend.

### 3.1 Auth Routes

```
/auth
  ├── /auth/login                         # Email + password login (calls pizzasys /auth/login)
  ├── /auth/forgot-password                # Password reset request (calls pizzasys /auth/forgot-password)
  └── /auth/reset-password                 # OTP verification + new password (calls pizzasys /auth/reset-password)
```

> **Note:** There is no `/auth/register` or `/auth/verify-email` route. User registration and email verification are managed entirely by pizzasys administrators.

### 3.2 Auth Components

```
LoginPage
├── EmailInput (required)
├── PasswordInput (required)
├── RememberMeCheckbox
├── ForgotPasswordLink → /auth/forgot-password
└── SubmitButton
│   └── POST pizzasys /api/v1/auth/login { email, password, client_type: 'web' }
│       └── On success: store Bearer token → redirect to dashboard

ForgotPasswordPage
├── EmailInput (required)
└── SubmitButton
    └── POST pizzasys /api/v1/auth/forgot-password { email }
        └── OTP sent to email by pizzasys

ResetPasswordPage (OTP-based)
├── OTPInput (6-digit code from email)
├── PasswordInput (required)
├── ConfirmPasswordInput (required)
└── SubmitButton
    ├── POST pizzasys /api/v1/auth/reset-otp-verify { email, otp }
    └── POST pizzasys /api/v1/auth/reset-password { email, otp, password, password_confirmation }
```

> **No RegisterPage** — user creation is managed by pizzasys administrators, not by the scheduling frontend.

### 3.3 Auth Flow (Bearer Token via pizzasys)

```
1. POST pizzasys /api/v1/auth/login { email, password, client_type: 'web' }
   → Returns Bearer token + user data
2. Store token in memory (or httpOnly cookie for persistence)
3. All scheduling API calls include: Authorization: Bearer {token}
4. Scheduling backend validates token via AuthTokenStoreScopeMiddleware → pizzasys /auth/token-verify
5. POST pizzasys /api/v1/auth/logout (with Bearer token) → Revokes token
6. GET pizzasys /api/v1/auth/me → Returns authenticated user (or 401)
```

Route guards redirect unauthenticated users to `/auth/login`. After login, users are redirected to the page they originally requested. On app load, `GET /api/v1/auth/me` (via pizzasys) validates the stored token — if 401, the token is cleared and the user is redirected to login.

---

## 4. Page & Route Architecture

### 4.1 Route Definitions

```
/scheduling
  ├── /scheduling/schedule                    # Weekly schedule view (manager)
  │   ├── ?location={id}                     # Location filter
  │   ├── ?week={YYYY-MM-DD}                # Week selection
  │   └── ?view=week|day|list               # View mode
  ├── /scheduling/my-schedule                 # Employee's own schedule
  ├── /scheduling/floor-view                  # FOH/BOH visual layout
  ├── /scheduling/stations                    # Kitchen station management
  │   └── /scheduling/stations/{id}          # Station detail + history
  ├── /scheduling/sections                    # FOH section setup
  │   └── /scheduling/sections/{id}          # Section detail + table layout
  ├── /scheduling/shift-types                  # Shift type configuration (admin) [FR-EXCEL-003]
  ├── /scheduling/coverage-chart               # Visual position coverage timeline [FR-EXCEL-016]
  ├── /scheduling/schedule?print=true          # Print-optimized schedule view [FR-EXCEL-017]
  ├── /scheduling/available-shifts            # Available/open shifts listing
  ├── /scheduling/swap-requests               # Shift swap management
  ├── /scheduling/time-off                    # Leave request management
  │   └── /scheduling/time-off/request       # New request form
  └── /scheduling/calendar                    # Calendar overview view

/time-tracking
  ├── /time-tracking/clock                    # Clock in/out interface
  ├── /time-tracking/timesheets               # Timesheet management (manager)
  ├── /time-tracking/my-timesheets            # Employee's own timesheets
  ├── /time-tracking/attendance               # Attendance overview
  └── /time-tracking/breaks                   # Break tracking

/team
  ├── /team/employees                         # Employee roster
  ├── /team/training                          # Training overview
  │   └── /team/training/{employee}           # Individual training progress
  ├── /team/cross-training                    # Cross-training matrix view [FR-EXCEL-004]
  │   └── /team/cross-training/{employee}     # Individual cross-training profile
  ├── /team/recognition                       # Employee recognition log [FR-EXCEL-010]
  │   └── /team/recognition/{employee}        # Individual recognition history
  ├── /team/availability                      # Availability management
  └── /team/documents                         # Employee documents

/compliance
  ├── /compliance/certifications              # All certifications overview
  └── /compliance/certifications/expiring     # Expiring soon

/communication
  ├── /communication/messages                 # Messaging inbox
  │   └── /communication/messages/{id}       # Conversation view
  ├── /communication/newsfeed                 # Newsfeed pages
  │   └── /communication/newsfeed/{pageId}   # Specific page
  ├── /communication/announcements            # Announcements list
  │   └── /communication/announcements/create # Create announcement

/tasks
  ├── /tasks                                  # Task overview (manager)
  ├── /tasks/my-tasks                        # Employee's assigned tasks
  ├── /tasks/templates                        # Task template management
  ├── /tasks/side-work                        # Side work templates
  └── /tasks/side-work/assignments            # Current side work assignments

/reports
  ├── /reports/labor                          # Labor cost reports
  ├── /reports/attendance                     # Attendance reports
  ├── /reports/overtime                       # Overtime reports
  ├── /reports/coverage                       # Coverage analysis reports
  └── /reports/hours-variance                 # Hours wanted vs given variance report [FR-EXCEL-006]

/settings
  ├── /settings/locations                     # Location management
  │   └── /settings/locations/{id}           # Location details + geofence
  ├── /settings/positions                     # Position & role management
  ├── /settings/shift-types                   # Shift type management (X1-X4 + combos) [FR-EXCEL-003]
  ├── /settings/operating-hours               # Store operating hours config [FR-EXCEL-015]
  ├── /settings/peak-hours                    # Peak hour rule config
  ├── /settings/tip-pools                     # Tip pool setup
  ├── /settings/leave-types                   # Leave type config
  ├── /settings/break-rules                   # Break rule config
  ├── /settings/overtime-rules                # OT rule config
  ├── /settings/holidays                      # Holiday management
  ├── /settings/integrations                  # Third-party integrations
  └── /settings/notifications                 # Notification preferences
```

### 4.2 Route Guards

```typescript
// All routes require authenticated Bearer token (validated via scheduling backend → pizzasys).
// Unauthenticated users are redirected to /auth/login.
// Role-based guards per page:

const routePermissions: Record<string, string[]> = {
  '/scheduling/schedule':       ['admin', 'manager'],
  '/scheduling/my-schedule':    ['employee', 'manager', 'admin'],
  '/scheduling/floor-view':     ['admin', 'manager'],
  '/scheduling/stations':       ['admin', 'manager'],
  '/scheduling/sections':       ['admin', 'manager'],
  '/scheduling/shift-types':    ['admin', 'manager'],
  '/scheduling/coverage-chart': ['admin', 'manager'],
  '/scheduling/available-shifts': ['employee', 'manager', 'admin'],
  '/time-tracking/timesheets':  ['admin', 'manager'],
  '/time-tracking/my-timesheets': ['employee', 'manager', 'admin'],
  '/team/training':             ['admin', 'manager'],
  '/team/cross-training':       ['admin', 'manager'],
  '/team/recognition':          ['admin', 'manager'],
  '/compliance/*':              ['admin', 'manager'],
  '/tasks/side-work':           ['admin', 'manager'],
  '/reports/*':                 ['admin', 'manager'],
  '/settings/*':                ['admin'],
  '/settings/tip-pools':        ['admin'],
  '/communication/*':           ['employee', 'manager', 'admin'],
};
```

---

## 5. Component Architecture

### 5.1 Scheduling Components

```
ScheduleView/
├── ScheduleToolbar
│   ├── LocationSelector
│   ├── WeekPicker (← / → arrows + date picker)
│   ├── ViewModeToggle (Week | Day | List | Floor)
│   ├── FilterBar (position, tag, day part)
│   │   └── ShiftTypeFilter (X1, X2, X3, X4, combos) ← NEW [FR-EXCEL-003]
│   └── ActionBar (Publish, Copy, Template, Print)
│       └── PrintButton ← NEW [FR-EXCEL-017] (triggers PrintableScheduleView)
├── ScheduleGrid (DnD context)
│   ├── ScheduleHeader (day columns with date + day part labels)
│   │   └── Supports configurable week start day ← NEW [FR-EXCEL-015]
│   ├── EmployeeRow (per employee)
│   │   ├── EmployeeInfo (avatar, name, position, hours total)
│   │   │   ├── TenureBadge ← NEW [FR-EXCEL-009] (90-day, 6-month, 1-year milestones)
│   │   │   └── EmploymentTypeBadge ← NEW [FR-EXCEL-008] (FT/PT/1099 indicator)
│   │   └── ShiftCell[] (per day slot)
│   │       ├── ShiftCard (draggable, resizable, color-coded by position)
│   │       │   ├── ShiftTime
│   │       │   ├── PositionBadge
│   │       │   ├── ShiftTypeBadge ← NEW [FR-EXCEL-003] (X1/X2/X3/X4 color-coded badge)
│   │       │   └── ShiftActions (edit, delete, copy, swap)
│   │       └── EmptySlot (droppable — click to create)
│   ├── UnassignedRow (shifts without employee — "Available Shifts")
│   └── TotalsFooter (daily hours, labor cost summary)
├── ShiftDetailPanel (slide-over panel)
│   ├── ShiftForm (time, position, employee, break, notes, tags)
│   ├── ConflictWarnings
│   └── TaskAssignment
├── ScheduleSummaryBar
│   ├── TotalHours
│   ├── LaborCost
│   ├── BudgetIndicator (vs. budget, color-coded)
│   └── CoverageGaps
└── SchedulePublishDialog
    ├── PublishPreview
    ├── NotificationOptions
    └── ConfirmButton
```

### 5.2 Time Tracking Components

```
TimeTrackingView/
├── ClockWidget
│   ├── ClockInButton (large, prominent)
│   ├── ActiveShiftInfo (current shift details)
│   ├── BreakControls (start/end break)
│   └── ClockOutButton
├── TimesheetView
│   ├── PayPeriodSelector
│   ├── TimesheetTable
│   │   ├── DayRow (date, shifts, total hours)
│   │   │   ├── TimeEntryRow (in/out times, breaks, hours, edit icon)
│   │   │   └── TimeEntryEditModal
│   │   └── PeriodSummary (regular, OT, total)
│   ├── TimesheetApprovalBar
│   │   ├── ApproveButton
│   │   ├── FlagButton
│   │   └── BulkActions
│   └── TimesheetFilters (location, employee, status)
└── AttendanceView
    ├── AttendanceDashboard
    │   ├── WhosWorkingNow (real-time badges)
    │   ├── LateArrivals
    │   ├── NoShows
    │   └── EarlyDepartures
    └── AttendanceLog (table)
```

### 5.3 Communication Components

```
CommunicationView/
├── MessageInbox
│   ├── ConversationList
│   │   ├── ConversationPreview (avatar, name, last message, unread badge)
│   │   └── ConversationSearch
│   ├── ConversationView
│   │   ├── MessageBubble (text, image, file, GIF)
│   │   ├── TypingIndicator (real-time)
│   │   ├── MessageInput (text + file upload + emoji + GIF picker)
│   │   └── ConversationHeader (name, members, mute toggle)
│   └── NewConversationDialog
│       ├── EmployeeMultiSelect
│       └── GroupNameInput
├── NewsfeedView
│   ├── PageSelector (tabs or sidebar)
│   ├── PostFeed
│   │   ├── PostCard (rich text, images, pinned indicator)
│   │   ├── CommentSection
│   │   └── PostComposer (TipTap rich editor)
│   └── PageSettingsDialog (visibility, permissions)
└── AnnouncementView
    ├── AnnouncementBanner (urgent, pinned at top)
    ├── AnnouncementList
    │   ├── AnnouncementCard
    │   └── ReadTrackingBadge
    └── AnnouncementForm
        ├── TitleInput
        ├── BodyEditor (rich text)
        ├── TargetSelector (all, location, position, individual)
        ├── ScheduleOptions (send now, schedule later)
        └── PriorityToggle (urgent/normal)
```

### 5.4 Shared / Reusable Components

```
Shared/
├── EmployeeSelect (searchable dropdown with avatar + position)
├── LocationSelect (dropdown with search)
├── PositionSelect (dropdown with color indicator)
├── DateRangePicker
├── WeekPicker
├── TimeRangePicker (start/end time with 15-min increments)
├── ColorPicker (for positions, tags)
├── TagMultiSelect
├── ConfirmDialog
├── EmptyState (illustration + message + action)
├── LoadingStates (skeleton, spinner, inline)
├── ErrorBoundary (with retry)
├── NotificationBell (header, real-time unread count)
├── AvatarGroup (stacked avatars for shift coverage)
└── CurrencyDisplay (formatted labor cost display)
```

---

## 6. Restaurant-Specific Components

### 6.1 FloorPlanView

Visual representation of the restaurant layout for FOH section management.

```
FloorPlanView/
├── FloorCanvas (interactive layout)
│   ├── SectionOverlay[] (colored regions for each section)
│   │   ├── TableMarker[] (numbered tables with capacity)
│   │   └── ServerAssignmentBadge (assigned server avatar + name)
│   ├── DragDropContext (drag employees onto sections)
│   └── ZoomControls (zoom in/out, fit to view)
├── SectionSidebar
│   ├── SectionList (all sections with status)
│   ├── UnassignedServers (available staff not yet assigned)
│   └── SectionCapacityBar (covers vs. capacity)
└── FloorPlanEditor (admin: add/arrange tables and sections)
```

### 6.2 KitchenBoardView

Station-based view similar to a kitchen display system (KDS).

```
KitchenBoardView/
├── StationGrid
│   ├── StationCard[] (one per kitchen station)
│   │   ├── StationName (e.g., "Grill", "Sauté", "Prep")
│   │   ├── AssignedEmployee (avatar + name + shift time)
│   │   ├── CoverageStatus (green ✅ / yellow ⚠️ / red ❌)
│   │   └── QuickAssignButton → opens employee picker
│   └── EmptyStationCard (unassigned — pulsing highlight)
├── ShiftTimeline (horizontal bar showing current shift coverage)
└── AvailableStaffPanel (drag from here to fill stations)
```

### 6.3 FOH/BOH Split View

The primary scheduling view for restaurants — split-screen layout.

```
FOHBOHSplitView/
├── SplitContainer
│   ├── FOHPanel (left side)
│   │   ├── PanelHeader ("Front of House")
│   │   ├── SectionList
│   │   │   ├── SectionCard[] (section name, tables, assigned server)
│   │   │   └── CoverageIndicator
│   │   └── FOHStaffList (servers, hosts, bartenders)
│   └── BOHPanel (right side)
│       ├── PanelHeader ("Back of House")
│       ├── StationList
│       │   ├── StationCard[] (station, assigned cook, status)
│       │   └── CoverageIndicator
│       └── BOHStaffList (line cooks, prep cooks, dishwashers)
├── PeakHourBanner (shows upcoming peaks + staff coverage)
├── DragContext (drag employees between sections/stations)
└── RoleColorLegend (Server=blue, Cook=red, Host=green, Bartender=purple, etc.)
```

### 6.4 PeakHourBanner

Shows upcoming peak hours and staffing coverage status.

```
PeakHourBanner/
├── PeakTimeList (e.g., "Lunch 11:30–1:30 PM", "Dinner 5:30–8:30 PM")
├── CoverageStatus per peak (✅ Fully staffed | ⚠️ 1 short | ❌ 3 short)
├── MinimumStaffIndicator (required vs. scheduled)
└── QuickAction: "Post Open Shift" for understaffed periods
```

### 6.5 CertificationBadge

Small badge showing food safety certification status — used in employee lists, schedule views, and profile pages.

```
CertificationBadge
├── StatusIcon (✅ valid | ⚠️ expiring within 30 days | ❌ expired)
├── CertName (e.g., "ServSafe", "Food Handler")
├── ExpiryDate
└── Tooltip (full cert details on hover)
```

### 6.6 SplitShiftCard

Visual card showing both segments of a split shift.

```
SplitShiftCard/
├── FirstSegment (time block, e.g., 10 AM – 2 PM)
├── BreakIndicator (dashed line with break duration, e.g., "2h break")
├── SecondSegment (time block, e.g., 4 PM – 9 PM)
└── TotalHoursLabel (calculated total excluding break)
```

### 6.7 SideWorkChecklist

Interactive checklist for side work task management.

```
SideWorkChecklist/
├── TaskList
│   ├── TaskItem[]
│   │   ├── Checkbox (toggle completion)
│   │   ├── TaskName (e.g., "Roll silverware", "Restock station")
│   │   ├── AssignedTo (employee name)
│   │   ├── CompletionTimestamp (auto-filled on check)
│   │   └── ManagerVerifyButton (✓ verified)
│   └── ProgressBar (X of Y tasks completed)
├── TemplateSelector (open / mid / close shift templates)
└── RoleFilter (filter tasks by role)
```

### 6.8 Food Safety Certification Dashboard

```
CertificationDashboard/
├── CertificationTable
│   ├── Columns: Employee | Certification | Issued | Expires | Status
│   ├── FilterBar (certification type, status: valid/expiring/expired)
│   └── BulkActions (bulk upload, bulk verify)
├── AlertBadges (count of expiring + expired certs)
├── CertDetailModal
│   ├── CertificateViewer (uploaded document)
│   ├── UploadNewCert (react-dropzone)
│   └── VerificationHistory
└── ExpiringCertsPanel (dedicated /compliance/certifications/expiring view)
```

### 6.9 Training Dashboard

```
TrainingDashboard/
├── EmployeeProgressTable
│   ├── Columns: Employee | Position/Station | Progress | Status
│   └── ClickToExpand → individual training details
├── TrainingCalendarOverlay (training shifts highlighted on schedule)
├── IndividualTrainingView (/team/training/{employee})
│   ├── ProgressTracker (per position/station)
│   ├── CompletedTrainingList
│   └── CertificateRecords
└── TrainingShiftBadge (used in schedule grid to mark training shifts)
```

### 6.10 Tip Pool Configuration

```
TipPoolSettings/
├── PoolGroupList
│   ├── PoolGroupCard[]
│   │   ├── PoolName (e.g., "Server Pool", "Bar Pool")
│   │   ├── EligiblePositions (multi-select)
│   │   ├── DistributionMethod (by hours / by role / custom split)
│   │   └── EditButton → TipPoolForm
│   └── AddPoolButton
└── TipPoolForm
    ├── PoolNameInput
    ├── PositionMultiSelect
    ├── DistributionMethodSelect
    └── CustomSplitConfig (if custom)
```

### 6.11 CrossTrainingMatrixView [FR-EXCEL-004]

Interactive matrix showing employee proficiency across stations/positions.

```
CrossTrainingMatrixView/
├── FilterBar
│   ├── LocationSelector
│   ├── PositionFilter
│   └── StationFilter
├── CrossTrainingGrid
│   ├── StationHeader[] (station name + coverage count)
│   ├── EmployeeRow[] (per employee)
│   │   ├── EmployeeName
│   │   └── ProficiencyCell[] (per station)
│   │       ├── ProficiencyLevel (color-coded 1-5 scale)
│   │       ├── EditableProficiencyInput (manager only — click to edit)
│   │       └── Tooltip (last updated, updated by)
│   └── CoverageSummaryRow (count of trained employees per station)
├── BulkUpdateMode
│   ├── MultiCellSelector (click-drag to select range)
│   ├── BulkProficiencyInput (set value for all selected cells)
│   └── SaveAllButton
└── ExportButton (CSV export of training matrix)
```

### 6.12 PrintableScheduleView [FR-EXCEL-017]

Print-optimized schedule layout matching the workbook printout format.

```
PrintableScheduleView/
├── PrintHeader
│   ├── LocationName
│   ├── WeekDates (e.g., "Week of March 23 - March 29, 2026")
│   └── GeneratedTimestamp
├── PrintableGrid
│   ├── DayColumns (per day of week)
│   ├── EmployeeRows (per employee)
│   │   ├── EmployeeName
│   │   ├── Position
│   │   ├── InTime / OutTime (per day)
│   │   └── DailyHours
│   └── TotalsRow (per-day totals)
├── PrintFooter
│   ├── TotalHoursPerEmployee
│   ├── WeeklyHoursSummary
│   └── ManagerSignatureLine
├── PrintButton (triggers browser print dialog with @media print styles)
└── PDFExportButton (POST to server-side PDF generation endpoint)
```

### 6.13 CoverageChartView [FR-EXCEL-016]

Visual timeline showing position-based coverage across operating hours.

```
CoverageChartView/
├── DaySelector (day of week tabs)
├── HourlyTimeline
│   ├── PositionRow[] (one row per position)
│   │   ├── PositionLabel
│   │   └── TimeBlock[] (OPEN / LUNCH / DINNER / CLOSE, color-coded)
│   │       ├── ScheduledCount (number of employees assigned)
│   │       └── RequiredCount (minimum staffing requirement)
│   └── TimeAxis (hourly labels across top)
├── GapHighlighter (red zones where scheduled < required)
├── PositionLegend (color key for positions)
└── AdjustStaffingButton (links to schedule view for quick fixes)
```

### 6.14 ShiftTypeSelector [FR-EXCEL-003]

Dropdown selector for named shift types; used in ShiftForm and ScheduleGrid ShiftCard.

```
ShiftTypeSelector/
├── ShiftTypeDropdown
│   ├── ShiftTypeOption[] (X1, X2, X3, X4, custom combos)
│   │   ├── ShiftTypeColorBadge (color swatch matching shift type)
│   │   ├── ShiftTypeName
│   │   └── ShiftTypeHours (default time range, e.g., "6AM-2PM")
│   └── CreateCustomOption (link to /settings/shift-types)
└── SelectedShiftTypeBadge (compact badge shown after selection)
```

> **Usage:** Embedded in `ShiftForm` (shift creation/edit) and rendered inside `ShiftCard` on the `ScheduleGrid`.

### 6.15 EmployeeProfileExtended [FR-EXCEL-005, FR-EXCEL-007, FR-EXCEL-008, FR-EXCEL-009, FR-EXCEL-010, FR-EXCEL-011]

Extended employee profile components for the detailed employee view.

```
EmployeeProfileExtended/
├── TenureBadge [FR-EXCEL-009]
│   ├── MilestoneIcon (90-day, 6-month, 1-year badges)
│   ├── HireDateDisplay
│   └── TenureDuration (calculated from hire date)
├── SafetyScoreGauge [FR-EXCEL-011]
│   ├── GaugeVisualization (0-100 score, color-coded arc)
│   ├── ScoreLabel
│   └── Tooltip (scoring factors breakdown)
├── AvailabilityPreferenceDisplay [FR-EXCEL-005]
│   ├── PreferenceBadge[] (OA=Open Avail, AM=Morning, PM=Evening, SS=Split Shift)
│   └── PreferenceNotes
├── UniformStatusBadge [FR-EXCEL-007]
│   ├── IssuedIndicator (issued / not issued)
│   └── ShirtCountDisplay (number of shirts issued)
├── EmploymentTypeBadge [FR-EXCEL-008]
│   ├── TypeLabel (FT / PT / 1099)
│   └── TypeColorIndicator
├── HoursVarianceIndicator [FR-EXCEL-006]
│   ├── WantedHours
│   ├── GivenHours
│   ├── VarianceBar (color-coded: green=matched, yellow=over, red=under)
│   └── VariancePercentage
└── RecognitionTimeline [FR-EXCEL-010]
    ├── RecognitionEntry[]
    │   ├── RecognitionDate
    │   ├── RecognitionType (letter, award, note)
    │   └── RecognitionDescription
    └── AddRecognitionButton (manager only)
```

---

## 7. State Management

### 7.1 Server State (React Query / TanStack Query)

```typescript
// Query key conventions:
const queryKeys = {
  schedules: {
    all: ['schedules'] as const,
    list: (filters: ScheduleFilters) => ['schedules', 'list', filters] as const,
    detail: (id: string) => ['schedules', 'detail', id] as const,
  },
  shifts: {
    all: ['shifts'] as const,
    list: (filters: ShiftFilters) => ['shifts', 'list', filters] as const,
    detail: (id: string) => ['shifts', 'detail', id] as const,
    myShifts: (week: string) => ['shifts', 'my', week] as const,
  },
  timeEntries: {
    active: ['timeEntries', 'active'] as const,
    list: (filters: TimeEntryFilters) => ['timeEntries', 'list', filters] as const,
  },
  conversations: {
    all: ['conversations'] as const,
    detail: (id: string) => ['conversations', 'detail', id] as const,
    messages: (id: string, page: number) => ['conversations', id, 'messages', page] as const,
  },
  notifications: {
    all: ['notifications'] as const,
    unreadCount: ['notifications', 'unread'] as const,
  },
  // Excel-derived feature query keys:
  shiftTypes: {
    all: ['shiftTypes'] as const,
    list: (locationId: string) => ['shiftTypes', 'list', locationId] as const,
  },
  crossTraining: {
    matrix: (filters: CrossTrainingFilters) => ['crossTraining', 'matrix', filters] as const,
    employee: (id: string) => ['crossTraining', 'employee', id] as const,
  },
  recognition: {
    list: (filters: RecognitionFilters) => ['recognition', 'list', filters] as const,
    employee: (id: string) => ['recognition', 'employee', id] as const,
  },
  coverage: {
    chart: (filters: CoverageFilters) => ['coverage', 'chart', filters] as const,
  },
  // ... same pattern for all domains
};

// Optimistic updates for schedule drag-and-drop:
// 1. User drags shift → optimistic update in cache
// 2. API call in background
// 3. On success: cache already correct (no flicker)
// 4. On failure: rollback from cache snapshot, show error toast
```

### 7.2 Client State (Zustand)

```typescript
// Schedule UI state (not persisted to server)
interface ScheduleUIStore {
  selectedLocationId: string | null;
  currentWeek: Date;
  viewMode: 'week' | 'day' | 'list' | 'floor';
  filters: {
    positionIds: string[];
    tagIds: string[];
    dayPartId: string | null;
    searchTerm: string;
  };
  selectedShiftId: string | null;
  isPublishing: boolean;
  isPanelOpen: boolean;
}

// Communication UI state
interface CommunicationUIStore {
  activeConversationId: string | null;
  isComposing: boolean;
  draftMessages: Record<string, string>; // conversationId → draft text
}

// Global scheduling state
interface SchedulingGlobalStore {
  unreadNotificationCount: number;
  unreadMessageCount: number;
  activeTimeEntry: TimeEntry | null; // For clock in/out widget
}

// Restaurant-specific stores
interface StationStore {
  stations: Station[];
  selectedStationId: string | null;
  stationAssignments: Record<string, string>; // stationId → employeeId
  coverageStatus: Record<string, 'green' | 'yellow' | 'red'>;
}

interface SectionStore {
  sections: Section[];
  selectedSectionId: string | null;
  sectionAssignments: Record<string, string>; // sectionId → employeeId
  tableLayout: TableLayout[];
}

interface CertificationStore {
  certifications: Certification[];
  expiringCount: number;
  expiredCount: number;
  filters: {
    type: string | null;
    status: 'valid' | 'expiring' | 'expired' | null;
  };
}

interface TrainingStore {
  trainingRecords: TrainingRecord[];
  selectedEmployeeId: string | null;
  progressByEmployee: Record<string, TrainingProgress>;
}

interface SideWorkStore {
  templates: SideWorkTemplate[];
  assignments: SideWorkAssignment[];
  completionStatus: Record<string, boolean>; // taskId → completed
}

// NEW — Excel-derived feature stores

interface CrossTrainingStore {
  matrix: CrossTrainingEntry[];
  filters: { locationId: string | null; positionId: string | null; stationId: string | null };
  bulkEditMode: boolean;
  selectedCells: string[]; // cellId[]
}

interface ShiftTypeStore {
  shiftTypes: ShiftType[];
  selectedShiftTypeId: string | null;
}

```

Zustand store exports:
- `useScheduleUIStore` — schedule view state
- `useCommunicationUIStore` — messaging state
- `useGlobalStore` — app-wide counters and active time entry
- `useStationStore` — kitchen station state management
- `useSectionStore` — FOH section state management
- `useCertificationStore` — food safety certification state
- `useTrainingStore` — training records and progress
- `useSideWorkStore` — side work templates and assignments
- `useCrossTrainingStore` — cross-training matrix state and bulk edit mode
- `useShiftTypeStore` — shift type selection and configuration

---

## 8. API Integration Layer

### 8.1 HTTP Client Configuration

```typescript
// API client using Bearer token authentication via pizzasys.
// Token obtained from pizzasys /api/v1/auth/login.
// All requests include Authorization: Bearer {token} header.

const schedulingApi = createApiClient({
  baseURL: '/api/v1',
  // Bearer token is set via Authorization header in request interceptor
  // XSRF-TOKEN cookie is automatically included by the browser
});
```

### 8.2 API Hook Pattern

```typescript
// Example: useShifts hook
export function useShifts(filters: ShiftFilters) {
  return useQuery({
    queryKey: queryKeys.shifts.list(filters),
    queryFn: () => schedulingApi.get('/shifts', { params: filters }),
    staleTime: 30_000, // 30 seconds
    refetchOnWindowFocus: true,
  });
}

// Mutation with optimistic update example:
export function useUpdateShift() {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: (data: UpdateShiftPayload) =>
      schedulingApi.patch(`/shifts/${data.id}`, data),
    onMutate: async (data) => {
      // Cancel outgoing queries
      await queryClient.cancelQueries({ queryKey: queryKeys.shifts.all });
      // Snapshot for rollback
      const previousShifts = queryClient.getQueryData(queryKeys.shifts.all);
      // Optimistic update
      queryClient.setQueryData(queryKeys.shifts.all, (old) => 
        optimisticallyUpdateShift(old, data)
      );
      return { previousShifts };
    },
    onError: (_err, _data, context) => {
      // Rollback on error
      queryClient.setQueryData(queryKeys.shifts.all, context?.previousShifts);
      toast.error('Failed to update shift');
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.shifts.all });
    },
  });
}
```

### 8.3 Error Handling

```typescript
// Global API error handler
// 401 → redirect to /auth/login (Bearer token expired/revoked)
// 403 → show "Permission denied" toast
// 422 → show field-level validation errors
// 429 → show "Rate limited, please wait" message
// 500 → show generic error with retry option
```

---

## 9. Real-Time / WebSocket Integration

### 9.1 Laravel Echo Setup

```typescript
// Integrated into existing dashboard's Echo instance
// Channels subscribed on page mount, unsubscribed on unmount

// Schedule page subscriptions:
useEffect(() => {
  const channel = echo.private(`location.${locationId}`);
  
  channel.listen('.schedule.updated', (event) => {
    queryClient.invalidateQueries({ queryKey: queryKeys.shifts.all });
  });
  
  channel.listen('.shift.created', (event) => {
    // Append to query cache for instant UI update
  });
  
  return () => channel.stopListening();
}, [locationId]);
```

### 9.2 Real-Time Features

| Feature | Channel | Event | UI Update |
|---------|---------|-------|-----------|
| Schedule changes | `location.{id}` | `schedule.updated` | Invalidate schedule query |
| Shift swap status | `user.{id}` | `swap.updated` | Update swap list + toast |
| New message | `conversation.{id}` | `message.new` | Append message + badge update |
| Typing indicator | `conversation.{id}` | `typing` | Show "X is typing..." |
| Notification | `user.{id}` | `notification.new` | Badge count + toast |
| Clock in/out | `location.{id}` | `attendance.updated` | Who's Working Now widget |
| Announcement | `org.{id}` | `announcement.new` | Banner + badge |

---

## 10. Drag-and-Drop Scheduling UI

### 10.1 Supported Interactions

| Action | Gesture | Behavior |
|--------|---------|----------|
| Move shift to different day | Drag horizontally | Update shift date, keep time |
| Reassign shift to different employee | Drag vertically | Update employee_id |
| Move to different day + employee | Drag diagonally | Update both date + employee |
| Create shift | Click empty slot | Open shift creation panel with pre-filled date + employee |
| Resize shift | Drag shift edge | Extend/shrink duration (15-min increments) |
| Copy shift | Alt + drag | Create duplicate shift at drop location |
| Multi-select + move | Shift + click, then drag | Move multiple shifts simultaneously |

### 10.2 Validation During Drag

Real-time validation while dragging (visual feedback):

```
During drag:
  - Target slot turns GREEN if valid
  - Target slot turns RED if conflict detected:
    → Employee already has shift at that time
    → Employee has unavailability
    → Would create clopening violation
    → Would exceed overtime threshold
  - Tooltip shows specific conflict reason
```

### 10.3 Technical Implementation (dnd-kit)

```
DndContext
├── SortableContext (per employee row)
│   └── useSortable (each ShiftCard)
├── useDroppable (each EmptySlot)
├── DragOverlay (ghost shift card shown while dragging)
└── onDragEnd → validate → optimistic update → API call
```

### 10.4 Conflict Detection (Client-Side)

Before placing a dropped shift, the client validates:

1. **Time overlap**: Does the employee have another shift at the same time?
2. **Unavailability**: Is the employee marked unavailable?
3. **Clopening**: Is there less than X hours between this shift and adjacent shifts?
4. **Overtime warning**: Would total weekly hours exceed overtime threshold?

If conflicts exist:
- Show warning dialog with specific conflicts
- Allow manager to override with confirmation
- Log override in shift notes

---

## 11. View Modes & Layouts

### 11.1 Week View (Default — Manager)

```
┌─────────────────────────────────────────────────────────────────────────┐
│ ◄ Mon Mar 23 - Sun Mar 29, 2026 ►   [Week|Day|List|Floor] [Publish]│
│ Location: [Downtown ▾]  Filter: [All Positions ▾]  [⚠️ 2 certs expiring] │
├──────────┬────────┬────────┬────────┬────────┬────────┬────────┬───┤
│          │  Mon   │  Tue   │  Wed   │  Thu   │  Fri   │  Sat   │Sun│
│ Employee │ Mar 23 │ Mar 24 │ Mar 25 │ Mar 26 │ Mar 27 │ Mar 28│ 29│
│ Station  │██PEAK██│        │        │██PEAK██│██PEAK██│██PEAK██│   │
├──────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ Jane D.  │▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│   │ 32h
│ Server   │9a-5p   │        │9a-5p   │9a-5p   │        │9a-5p   │   │ $480
│ Sec: A   │        │        │        │        │        │        │   │
├──────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ John S.⚠️│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│   │ 32h
│ Cook     │        │10a-6p  │10a-6p  │        │10a-6p  │10a-6p  │   │ $576
│ Stn:Grill│        │        │        │        │        │        │   │
├──────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ Amy L.   │▓▓▓ │ ▓▓▓│        │        │▓▓▓ │ ▓▓▓│        │   │ 24h
│ Server   │10a-2p│4-9p  │        │        │10a-2p│4-9p  │        │   │ $360
│ Sec: B   │┄split┄┄┄┄┄┄│        │        │┄split┄┄┄┄┄┄│        │   │
├──────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ Open     │▓▓▓▓▓▓▓│        │        │▓▓▓▓▓▓▓│        │        │   │
│ Shifts   │2 avail │        │        │1 avail │        │        │   │
├──────────┴────────┴────────┴────────┴────────┴────────┴────────┴───┤
│ Total:  │ 24h    │ 16h    │ 24h    │ 16h    │ 16h    │ 24h   │0h│
│ Cost:   │ $360   │ $288   │ $360   │ $240   │ $288   │ $360  │$0│
│ Budget: ████████████████████░░░░░░░  $1,896 / $2,500 (75.8%)     │
└─────────────────────────────────────────────────────────────────────────┘

Legend:
  ██PEAK██  = Peak hour columns (shaded background)
  ⚠️        = Certification expiring warning icon
  ┄split┄  = Split shift visual (two connected blocks with break gap)
  Sec: X   = Assigned FOH section
  Stn: X   = Assigned BOH station
```

### 11.2 Day View

Detailed view of single day with hour-by-hour timeline:

```
6AM  7   8   9   10  11  12  1PM  2   3   4   5   6   7   8   9   10
├────┼───┼───┼───┼───┼───┼───┼────┼───┼───┼───┼───┼───┼───┼───┼───┤
Jane │         |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓|
John │              |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓|
Open │    |░░░░░░░░░░░░░|                |░░░░░░░|
```

### 11.3 List View

Table format for easy scanning and bulk actions:

| Employee | Date | Start | End | Position | Location | Hours | Status |
|----------|------|-------|-----|----------|----------|-------|--------|
| Jane D. | Mon 3/23 | 9:00 AM | 5:00 PM | Server | Downtown | 8.0 | Published |

### 11.4 Employee View (My Schedule)

Simplified view showing only the authenticated employee's shifts:

```
┌──────────────────────────────────────┐
│ My Schedule — March 23-29, 2026       │
├──────────────────────────────────────┤
│ Monday, March 23                      │
│ ▓ Server @ Downtown   9:00AM - 5:00PM │
│   Break: 12:00 - 12:30               │
│   Tasks: Opening Checklist            │
├──────────────────────────────────────┤
│ Tuesday, March 24                     │
│ No shift scheduled                    │
├──────────────────────────────────────┤
│ ...                                   │
└──────────────────────────────────────┘
│ This week: 32 hours                   │
│ Next shift: Wed 9:00 AM              │
└──────────────────────────────────────┘
```

---

## 12. Forms & Validation

### 12.1 Shift Form

```
Fields:
  - Employee       (required*) — EmployeeSelect (* optional for available shifts)
  - Position       (required) — PositionSelect
  - Location       (required, pre-filled from schedule) — LocationSelect
  - Date           (required) — DatePicker
  - Start Time     (required) — TimePicker (15-min increments)
  - End Time       (required) — TimePicker (15-min increments)
  - Break          (optional) — BreakConfig (start, duration, paid/unpaid)
  - Tags           (optional) — TagMultiSelect
  - Notes          (optional) — TextArea
  - Color Override  (optional) — ColorPicker
  - Mark as Available (checkbox) — only if no employee assigned
  - Attach Task Template (optional) — TaskTemplateSelect

Validation:
  - End time must be after start time
  - Shift duration > 0 and ≤ 24 hours
  - Duplicate conflict check (async validation)
  - Required break if shift > threshold (from org break rules)
```

### 12.2 Leave Request Form

```
Fields:
  - Leave Type     (required) — LeaveTypeSelect
  - Start Date     (required) — DatePicker
  - End Date       (required) — DatePicker
  - Notes          (optional) — TextArea

Validation:
  - End date ≥ start date
  - PTO balance sufficient (async check)
  - No blackout dates
```

### 12.3 Timesheet Edit Form

```
Fields:
  - Clock In       (required) — DateTimePicker
  - Clock Out      (required) — DateTimePicker
  - Break Start    (optional) — TimePicker
  - Break End      (optional) — TimePicker
  - Notes          (required for edits) — TextArea (reason for edit)

Validation:
  - Clock out after clock in
  - Break within clock in/out window
  - Manager must provide reason for edits
```

---

## 13. Notification UI

### 13.1 Notification Bell (Header)

```
┌─────────────────────────────┐
│ 🔔 (8)                      │  ← Badge count in header
├─────────────────────────────┤
│ Notifications                │
├─────────────────────────────┤
│ 🆕 New schedule published   │  ← Unread (bold)
│    5 minutes ago             │
├─────────────────────────────┤
│ 🆕 Jane wants to swap shifts│
│    12 minutes ago     [Act]  │  ← Actionable notification
├─────────────────────────────┤
│    Timesheet approved        │  ← Read (normal weight)
│    2 hours ago               │
├─────────────────────────────┤
│ Mark all as read    View All │
└─────────────────────────────┘
```

### 13.2 Toast Notifications

Real-time events trigger toast notifications (bottom-right):

```
┌────────────────────────────┐
│ ℹ️ Schedule Updated         │
│ A shift was added to your  │
│ schedule for Thursday.     │
│              [View] [Close] │
└────────────────────────────┘
```

### 13.3 Announcement Banners

Urgent announcements display as a dismissible banner at the top of the page:

```
┌─────────────────────────────────────────────────────────┐
│ ⚠️ URGENT: Store closing early today due to maintenance.    │  [×]
│ All shifts after 3pm are cancelled. —Manager            │
└─────────────────────────────────────────────────────────┘
```

---

## 14. Messaging & Communication UI

### 14.1 Message Layout

Split-pane layout (responsive):

```
┌──────────────────┬──────────────────────────────────────┐
│ Conversations    │  Conversation: Team Chat              │
│                  │                                       │
│ 🔍 Search...     │  Jane D.          10:30 AM            │
│                  │  Can someone cover my shift on Fri?   │
│ ● Team Chat (2) │                                       │
│   Last: Can some │          You              10:32 AM    │
│ ● Jane D.       │          I can do it!                  │
│   Last: Thanks!  │                                       │
│ ○ John S.       │  Jane D.          10:33 AM            │
│   Last: See you  │  Thanks! I'll submit the swap.        │
│                  │                                       │
│ [New Message]    │  ┌────────────────────────────────┐   │
│                  │  │ Type a message...    📎 😊 [Send]│   │
│                  │  └────────────────────────────────┘   │
└──────────────────┴──────────────────────────────────────┘
```

### 14.2 Newsfeed Layout

```
┌──────────────────────────────────────────────────────────┐
│ Newsfeed  [Company News | Kitchen Tips | Safety Updates]  │
├──────────────────────────────────────────────────────────┤
│ 📌 PINNED — Manager Notice                    Mar 22    │
│ New hand-washing protocol starts Monday.                 │
│ Please review the poster in the break room.              │
│ 💬 3 comments  👁 12 views                    [Comment]  │
├──────────────────────────────────────────────────────────┤
│ Jane D.                                        Mar 21    │
│ Great team effort last weekend! Record sales! 🎉         │
│ 💬 5 comments  👁 18 views                    [Comment]  │
└──────────────────────────────────────────────────────────┘
```

---

## 15. Time Tracking & Timesheets UI

### 15.1 Clock Widget (Employee)

```
┌────────────────────────────────────┐
│  ⏱ Time Clock                      │
│                                    │
│  Today's Shift: Server @ Downtown  │
│  9:00 AM - 5:00 PM                │
│                                    │
│  ┌────────────────────────────┐    │
│  │    ▶ CLOCK IN              │    │  ← Large button
│  │     9:00 AM                │    │
│  └────────────────────────────┘    │
│                                    │
│  After clocking in:                │
│  ┌──────────────┐ ┌────────────┐   │
│  │ ☕ BREAK     │ │ ⏹ CLOCK OUT│   │
│  └──────────────┘ └────────────┘   │
│                                    │
│  Worked today: 4h 32m              │
│  Break: 30m (12:00 - 12:30)       │
│  This week: 28h 32m               │
└────────────────────────────────────┘
```

### 15.2 Timesheet View (Manager)

```
┌──────────────────────────────────────────────────────────────┐
│ Timesheets — Pay Period: Mar 17-30, 2026   [◄] [►]   [Export]│
│ Location: [All ▾]  Status: [All ▾]  [Bulk Approve]          │
├──────────┬──────┬──────┬───────┬──────┬────────┬─────────────┤
│ Employee │ Reg  │ OT   │ Break │Total │ Status │ Actions     │
├──────────┼──────┼──────┼───────┼──────┼────────┼─────────────┤
│ ☑ Jane D│ 76.0 │ 4.0  │ 10.0  │ 80.0 │ ⏳Pending│ ✅ 🚩 👁    │
│ ☑ John S│ 80.0 │ 0.0  │ 10.0  │ 80.0 │ ✅Approved│ 👁         │
│ ☐ Amy L.│ 72.0 │ 0.0  │  9.0  │ 72.0 │ 🚩Flagged │ ✅ 👁       │
└──────────┴──────┴──────┴───────┴──────┴────────┴─────────────┘
```

---

## 16. Reports & Exports UI

### 16.1 Report Dashboard

```
┌──────────────────────────────────────────────────────────┐
│ Reports                                                   │
├──────────────────────────────────────────────────────────┤
│ ┌────────────────┐ ┌────────────────┐ ┌────────────────┐ │
│ │ 💰 Labor Cost  │ │ 📊 Coverage   │ │ 👤 Attendance  │ │
│ │                │ │                │ │                │ │
│ │ ██████████     │ │ 92% covered  │ │ 96.2%          │ │
│ │ $12,400/wk    │ │ ▁▃▅▇██▇▅ peaks│ │ On-time rate   │ │
│ │ ▲ 3.2%        │ │ 3 gaps/week  │ │ ▼ 1.1%        │ │
│ │ [View Report]  │ │ [View Report]  │ │ [View Report]  │ │
│ └────────────────┘ └────────────────┘ └────────────────┘ │
│                                                           │
│ Date Range: [Last 4 weeks ▾]  Location: [All ▾]          │
│                                                           │
│ Labor Cost vs Budget                                      │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ $15k ┤                                               │ │
│ │      ┤    ──Budget                                   │ │
│ │ $12k ┤ ╱╲  ╱╲                                       │ │
│ │      ┤╱  ╲╱  ╲──Actual                              │ │
│ │  $9k ┤                                               │ │
│ │      ├───┬───┬───┬───┬───┬───┬───┬───               │ │
│ │      W1  W2  W3  W4  W5  W6  W7  W8                 │ │
│ └──────────────────────────────────────────────────────┘ │
│                                                           │
│ [Export CSV]  [Export PDF]  [Schedule Report]              │
└──────────────────────────────────────────────────────────┘
```

### 16.2 Export Flow

1. User selects report type + date range + filters
2. Click "Export CSV" or "Export PDF"
3. If data is small → instant client-side download
4. If data is large → async job; user gets notification when ready with download link

---

## 17. Accessibility

### 17.1 WCAG 2.1 AA Compliance

| Requirement | Implementation |
|-------------|---------------|
| Keyboard navigation | All interactive elements focusable, logical tab order |
| Drag-and-drop alternative | Keyboard shortcuts: select shift → arrow keys → Enter to place |
| Screen reader | ARIA labels on schedule grid cells, live regions for real-time updates |
| Color contrast | 4.5:1 minimum for text, 3:1 for large text/icons |
| Color-blind safe | Not relying on color alone — patterns/icons supplement position colors |
| Focus indicators | Visible focus ring on all interactive elements |
| Reduced motion | `prefers-reduced-motion` respected for animations |
| Error identification | Form errors announced via `aria-describedby` |

### 17.2 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `←` / `→` | Navigate to previous/next week |
| `N` | New shift (in schedule view) |
| `P` | Publish schedule |
| `Esc` | Close panel/modal |
| `F` | Focus filter bar |
| `/` | Focus search |
| `G` then `F` | Go to Floor View (FOH/BOH) |
| `G` then `S` | Go to Stations |
| `G` then `E` | Go to Sections |
| `G` then `C` | Go to Certifications |
| `G` then `T` | Go to Training |

---

## 18. Performance Optimization

### 18.1 Strategies

| Strategy | Implementation |
|----------|---------------|
| Code splitting | Dynamic imports for heavy pages (reports, messaging) |
| Lazy loading | Schedule grid loads visible rows; virtualized list for 100+ employees |
| Prefetching | Prefetch next/previous week schedule on hover |
| Image optimization | Next.js `Image` component for avatars; lazy loading below fold |
| Bundle size | Tree-shaking; date library imports per function |
| Caching | React Query stale-while-revalidate for 30s on schedule data |
| Virtualization | `@tanstack/react-virtual` for employee list, message history |
| Debouncing | Search inputs debounced 300ms; drag validation throttled 100ms |

### 18.2 Performance Targets

| Metric | Target |
|--------|--------|
| LCP (Largest Contentful Paint) | < 2.5s |
| FID (First Input Delay) | < 100ms |
| CLS (Cumulative Layout Shift) | < 0.1 |
| Schedule load (100 employees, 1 week) | < 1s |
| Shift drag-and-drop feedback | < 50ms |
| Message send → appear | < 200ms |

---

## 19. Traceability Matrix

| Page / Feature | SRS Requirements | Backend API Endpoints |
|---------------|-----------------|----------------------|
| **Authentication** | | |
| Login Page | FR-AUTH-001 | POST pizzasys /api/v1/auth/login |
| Registration (invite) | FR-AUTH-002 | POST /api/register |
| Forgot / Reset Password | FR-AUTH-003 | POST /api/forgot-password, POST /api/reset-password |
| Email Verification | FR-AUTH-004 | POST /api/verify-email |
| **Core Scheduling** | | |
| Schedule (Week/Day view) | FR-SCHED-001 | GET /schedules, GET /shifts, POST /shifts |
| Shift Templates | FR-SCHED-002 | GET/POST /shift-templates, POST .../apply |
| Schedule Templates | FR-SCHED-003 | GET/POST /schedule-templates, POST .../apply |
| Copy Schedule | FR-SCHED-003 | POST /schedules/{id}/copy |
| Publish Schedule | FR-SCHED-001 | POST /schedules/{id}/publish |
| Available Shifts | FR-SCHED-006 | GET /available-shifts, POST .../apply |
| Shift Swaps | FR-SCHED-009 | GET/POST /shift-swaps, POST .../respond, .../approve |
| Unavailability | FR-SCHED-010 | GET/POST /unavailability |
| Day Parts | FR-SCHED-011 | GET /day-parts |
| Calendar Sync | FR-SCHED-012 | GET /calendar/feed |
| Auto-Assign | FR-SCHED-013 | POST /schedules/{id}/auto-assign |
| Tags | FR-SCHED-014 | GET /tags |
| Conflict Detection | FR-SCHED-016 | POST /shifts/{id}/validate |
| **Restaurant Views** | | |
| FOH/BOH Split View | FR-REST-001 | GET /floor-view, GET /stations, GET /sections |
| Station Management | FR-REST-002 | GET/POST /stations, PATCH /stations/{id} |
| Section Management | FR-REST-003 | GET/POST /sections, PATCH /sections/{id} |
| Floor Plan View | FR-REST-004 | GET /floor-plan/{locationId} |
| Peak Hour Banner | FR-REST-005 | GET /peak-hours/{locationId} |
| Split Shift Display | FR-REST-006 | GET /shifts (includes split shift data) |
| **Time Tracking** | | |
| Clock In/Out | FR-TIME-001 | POST /time-entries/clock-in, clock-out |
| Timesheets | FR-TIME-003, 005 | GET /timesheets, POST .../approve |
| Attendance | FR-TIME-009-013 | GET /dashboard/manager |
| **Leave & PTO** | | |
| Leave Requests | FR-SCHED-007, FR-PTO-001 | GET/POST /leave-requests |
| PTO Balances | FR-PTO-002 | GET /my/pto-balances |
| **Communication** | | |
| Messaging | FR-COMM-001, 002, 005 | GET/POST /conversations, /messages |
| Newsfeed | FR-COMM-003, 006 | GET/POST /newsfeed-pages, /posts |
| Announcements | FR-COMM-004 | GET/POST /announcements |
| **Tasks** | | |
| Task Board | FR-TASK-001, 002 | GET/POST /tasks, /task-templates |
| Side Work Management | FR-REST-007 | GET/POST /side-work-templates, /side-work-assignments |
| Side Work Checklist | FR-REST-008 | PATCH /side-work-assignments/{id}/complete |
| **Compliance & Training** | | |
| Certification Dashboard | FR-REST-009 | GET /certifications, POST /certifications |
| Expiring Certifications | FR-REST-010 | GET /certifications/expiring |
| Training Dashboard | FR-REST-011 | GET /training-records, GET /training-records/{employee} |
| Training Progress | FR-REST-012 | PATCH /training-records/{id} |
| **Team** | | |
| Employees | FR-EMP-001 | GET /employees |
| Documents | FR-DOC-001, 002 | GET/POST /employees/{id}/documents |
| **Reports** | | |
| Labor Cost Reports | FR-LABOR-001-008 | GET /labor-costs, /budgets |
| Attendance Reports | FR-REPORT-004 | GET /reports/attendance |
| Overtime Reports | FR-REPORT-005 | GET /reports/overtime |
| Coverage Analysis Reports | FR-REST-013 | GET /reports/coverage |
| **Settings** | | |
| Settings (Locations) | FR-SCHED-017 | GET/POST /locations |
| Settings (Positions & Roles) | FR-SCHED-018 | GET/POST /positions |
| Settings (Peak Hour Rules) | FR-REST-014 | GET/POST /peak-hour-rules |
| Settings (Tip Pools) | FR-REST-015 | GET/POST /tip-pools |
| Settings (Integrations) | FR-INT-001-003 | GET/POST /integrations |
| Settings (Notifications) | — | GET/PATCH /notification-preferences |
| **Excel-Derived Features (sched-2026-004)** | | |
| Shift Type Selector | FR-EXCEL-003 | GET /shift-types |
| Shift Type Config (Settings) | FR-EXCEL-003 | GET/POST/PATCH/DELETE /shift-types |
| Cross-Training Matrix | FR-EXCEL-004 | GET /cross-training, GET /cross-training/{employee} |
| Cross-Training Profile | FR-EXCEL-004 | GET /cross-training/{employee}, PATCH /cross-training |
| Availability Preferences | FR-EXCEL-005 | GET/PATCH /employees/{id}/availability-preferences |
| Hours Variance Report | FR-EXCEL-006 | GET /reports/hours-variance |
| Uniform Tracking | FR-EXCEL-007 | GET/PATCH /employees/{id}/uniform-status |
| Employment Type (FT/PT/1099) | FR-EXCEL-008 | GET /employees (includes employment_type) |
| Tenure Badges | FR-EXCEL-009 | GET /employees (includes hire_date, tenure) |
| Recognition Log | FR-EXCEL-010 | GET/POST /recognition, GET /recognition/{employee} |
| Safety Score Gauge | FR-EXCEL-011 | GET /employees/{id}/safety-score |
| Operating Hours Config | FR-EXCEL-015 | GET/PATCH /locations/{id}/operating-hours |
| Coverage Chart | FR-EXCEL-016 | GET /coverage-chart |
| Printable Schedule | FR-EXCEL-017 | GET /schedules/{id}/print, POST /schedules/{id}/pdf |


---

*End of Frontend Scope Document*  
*Version 2.1 — March 23, 2026*
