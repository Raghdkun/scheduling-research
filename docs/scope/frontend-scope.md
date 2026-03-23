# Frontend Scope Document
# Employee Scheduling System — Next.js Dashboard Pages

**Version:** 1.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-001  

---

## Table of Contents

1. [Overview & Integration with Existing Dashboard](#1-overview--integration-with-existing-dashboard)
2. [Technology Stack](#2-technology-stack)
3. [Page & Route Architecture](#3-page--route-architecture)
4. [Component Architecture](#4-component-architecture)
5. [State Management](#5-state-management)
6. [API Integration Layer](#6-api-integration-layer)
7. [Real-Time / WebSocket Integration](#7-real-time--websocket-integration)
8. [Drag-and-Drop Scheduling UI](#8-drag-and-drop-scheduling-ui)
9. [View Modes & Layouts](#9-view-modes--layouts)
10. [Forms & Validation](#10-forms--validation)
11. [Notification UI](#11-notification-ui)
12. [Messaging & Communication UI](#12-messaging--communication-ui)
13. [Time Tracking & Timesheets UI](#13-time-tracking--timesheets-ui)
14. [Reports & Exports UI](#14-reports--exports-ui)
15. [Accessibility](#15-accessibility)
16. [Performance Optimization](#16-performance-optimization)
17. [Traceability Matrix](#17-traceability-matrix)

---

## 1. Overview & Integration with Existing Dashboard

### 1.1 Integration Model

The scheduling features are **new pages within an existing Next.js dashboard** application. They share:

- **Global layout**: Existing sidebar, top navigation, auth context
- **Auth**: JWT tokens already managed by the existing dashboard (from Central Auth)
- **Theme**: Existing design system / component library
- **Routing**: New routes under `/scheduling/*` namespace

The scheduling module does NOT have its own login, auth, or standalone layout.

### 1.2 Entry Points

```
Existing Dashboard Sidebar:
  ├── [existing pages]
  ├── 📅 Scheduling        ← NEW section
  │   ├── Schedule
  │   ├── Available Shifts
  │   ├── Swap Requests
  │   ├── Time Off
  │   └── Calendar
  ├── ⏱ Time Tracking       ← NEW section
  │   ├── Time Clock
  │   ├── Timesheets
  │   └── Attendance
  ├── 💬 Communication       ← NEW section
  │   ├── Messages
  │   ├── Newsfeed
  │   └── Announcements
  ├── ✅ Tasks               ← NEW section
  ├── 📊 Reports            ← NEW section
  │   ├── Labor Costs
  │   ├── Payroll
  │   └── Attendance
  └── ⚙️ Settings           ← NEW sub-pages
      ├── Scheduling Settings
      ├── Locations & Positions
      ├── Leave Types
      ├── Break & OT Rules
      ├── Geofences
      └── Integrations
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

## 3. Page & Route Architecture

### 3.1 Route Definitions

```
/scheduling
  ├── /scheduling/schedule                    # Weekly schedule view (manager)
  │   ├── ?location={id}                     # Location filter
  │   ├── ?week={YYYY-MM-DD}                # Week selection
  │   └── ?view=week|day|list               # View mode
  ├── /scheduling/my-schedule                 # Employee's own schedule
  ├── /scheduling/available-shifts            # Available/open shifts listing
  ├── /scheduling/swap-requests               # Shift swap management
  ├── /scheduling/time-off                    # Leave request management
  │   └── /scheduling/time-off/request       # New request form
  ├── /scheduling/calendar                    # Calendar overview view

/time-tracking
  ├── /time-tracking/clock                    # Clock in/out interface
  ├── /time-tracking/timesheets               # Timesheet management (manager)
  │   └── ?pay_period={YYYY-MM-DD}
  ├── /time-tracking/my-timesheets            # Employee's own timesheets
  ├── /time-tracking/attendance               # Attendance overview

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

/reports
  ├── /reports/labor                          # Labor cost reports
  ├── /reports/payroll                        # Payroll reports
  ├── /reports/attendance                     # Attendance reports
  ├── /reports/sales                          # Sales/revenue reports

/settings
  ├── /settings/scheduling                    # Scheduling settings
  ├── /settings/locations                     # Location management
  │   └── /settings/locations/{id}           # Location details + geofence
  ├── /settings/positions                     # Position management
  ├── /settings/leave-types                   # Leave type config
  ├── /settings/break-rules                   # Break rule config
  ├── /settings/overtime-rules                # OT rule config
  ├── /settings/holidays                      # Holiday management
  ├── /settings/integrations                  # POS, Payroll connections
  └── /settings/notifications                 # Notification preferences
```

### 3.2 Route Guards

```typescript
// All /scheduling/* routes require:
// 1. Authenticated (JWT valid)
// 2. Has scheduling module access
// 3. Role-based guards per page:

const routePermissions: Record<string, string[]> = {
  '/scheduling/schedule':       ['admin', 'manager'],
  '/scheduling/my-schedule':    ['employee', 'manager', 'admin'],
  '/scheduling/available-shifts': ['employee', 'manager', 'admin'],
  '/time-tracking/timesheets':  ['admin', 'manager'],
  '/time-tracking/my-timesheets': ['employee', 'manager', 'admin'],
  '/reports/*':                 ['admin', 'manager'],
  '/settings/*':                ['admin'],
  '/communication/*':           ['employee', 'manager', 'admin'],
};
```

---

## 4. Component Architecture

### 4.1 Scheduling Components

```
ScheduleView/
├── ScheduleToolbar
│   ├── LocationSelector
│   ├── WeekPicker (← / → arrows + date picker)
│   ├── ViewModeToggle (Week | Day | List)
│   ├── FilterBar (position, tag, day part)
│   └── ActionBar (Publish, Copy, Template, Print)
├── ScheduleGrid (DnD context)
│   ├── ScheduleHeader (day columns with date + day part labels)
│   ├── EmployeeRow (per employee)
│   │   ├── EmployeeInfo (avatar, name, position, hours total)
│   │   └── ShiftCell[] (per day slot)
│   │       ├── ShiftCard (draggable, resizable, color-coded by position)
│   │       │   ├── ShiftTime
│   │       │   ├── PositionBadge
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

### 4.2 Time Tracking Components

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

### 4.3 Communication Components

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

### 4.4 Shared / Reusable Components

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

## 5. State Management

### 5.1 Server State (React Query / TanStack Query)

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
  // ... same pattern for all domains
};

// Optimistic updates for schedule drag-and-drop:
// 1. User drags shift → optimistic update in cache
// 2. API call in background
// 3. On success: cache already correct (no flicker)
// 4. On failure: rollback from cache snapshot, show error toast
```

### 5.2 Client State (Zustand)

```typescript
// Schedule UI state (not persisted to server)
interface ScheduleUIStore {
  selectedLocationId: string | null;
  currentWeek: Date;
  viewMode: 'week' | 'day' | 'list';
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
```

---

## 6. API Integration Layer

### 6.1 HTTP Client Configuration

```typescript
// Shared API client (built on existing dashboard's HTTP client)
// Uses the existing auth interceptor that attaches JWT
// Base URL configured per environment

const schedulingApi = createApiClient({
  baseURL: '/api/v1',
  // Auth interceptor already configured by existing dashboard
});
```

### 6.2 API Hook Pattern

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

### 6.3 Error Handling

```typescript
// Global API error handler
// 401 → redirect to Central Auth login (handled by existing dashboard)
// 403 → show "Permission denied" toast
// 422 → show field-level validation errors
// 429 → show "Rate limited, please wait" message
// 500 → show generic error with retry option
```

---

## 7. Real-Time / WebSocket Integration

### 7.1 Laravel Echo Setup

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

### 7.2 Real-Time Features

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

## 8. Drag-and-Drop Scheduling UI

### 8.1 Supported Interactions

| Action | Gesture | Behavior |
|--------|---------|----------|
| Move shift to different day | Drag horizontally | Update shift date, keep time |
| Reassign shift to different employee | Drag vertically | Update employee_id |
| Move to different day + employee | Drag diagonally | Update both date + employee |
| Create shift | Click empty slot | Open shift creation panel with pre-filled date + employee |
| Resize shift | Drag shift edge | Extend/shrink duration (15-min increments) |
| Copy shift | Alt + drag | Create duplicate shift at drop location |
| Multi-select + move | Shift + click, then drag | Move multiple shifts simultaneously |

### 8.2 Validation During Drag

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

### 8.3 Technical Implementation (dnd-kit)

```
DndContext
├── SortableContext (per employee row)
│   └── useSortable (each ShiftCard)
├── useDroppable (each EmptySlot)
├── DragOverlay (ghost shift card shown while dragging)
└── onDragEnd → validate → optimistic update → API call
```

### 8.4 Conflict Detection (Client-Side)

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

## 9. View Modes & Layouts

### 9.1 Week View (Default — Manager)

```
┌──────────────────────────────────────────────────────────────────┐
│ ◄ Mon Mar 23 - Sun Mar 29, 2026 ►   [Week|Day|List]   [Publish]│
│ Location: [Downtown Branch ▾]    Filter: [All Positions ▾]       │
├────────┬────────┬────────┬────────┬────────┬────────┬────────┬───┤
│        │  Mon   │  Tue   │  Wed   │  Thu   │  Fri   │  Sat   │Sun│
│Employee│ Mar 23 │ Mar 24 │ Mar 25 │ Mar 26 │ Mar 27 │ Mar 28│ 29│
├────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ Jane D.│▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│   │ 32h
│ Server │9a-5p   │        │9a-5p   │9a-5p   │        │9a-5p   │   │ $480
├────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ John S.│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│        │▓▓▓▓▓▓▓│▓▓▓▓▓▓▓│   │ 32h
│ Cook   │        │10a-6p  │10a-6p  │        │10a-6p  │10a-6p  │   │ $576
├────────┼────────┼────────┼────────┼────────┼────────┼────────┼───┤
│ Open   │▓▓▓▓▓▓▓│        │        │▓▓▓▓▓▓▓│        │        │   │
│ Shifts │2 avail │        │        │1 avail │        │        │   │
├────────┴────────┴────────┴────────┴────────┴────────┴────────┴───┤
│ Total:  │ 24h    │ 16h    │ 24h    │ 16h    │ 16h    │ 24h   │0h│
│ Cost:   │ $360   │ $288   │ $360   │ $240   │ $288   │ $360  │$0│
│ Budget: ████████████████████░░░░░░░  $1,896 / $2,500 (75.8%)     │
└──────────────────────────────────────────────────────────────────┘
```

### 9.2 Day View

Detailed view of single day with hour-by-hour timeline:

```
6AM  7   8   9   10  11  12  1PM  2   3   4   5   6   7   8   9   10
├────┼───┼───┼───┼───┼───┼───┼────┼───┼───┼───┼───┼───┼───┼───┼───┤
Jane │         |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓|
John │              |▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓|
Open │    |░░░░░░░░░░░░░|                |░░░░░░░|
```

### 9.3 List View

Table format for easy scanning and bulk actions:

| Employee | Date | Start | End | Position | Location | Hours | Status |
|----------|------|-------|-----|----------|----------|-------|--------|
| Jane D. | Mon 3/23 | 9:00 AM | 5:00 PM | Server | Downtown | 8.0 | Published |

### 9.4 Employee View (My Schedule)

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

## 10. Forms & Validation

### 10.1 Shift Form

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

### 10.2 Leave Request Form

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

### 10.3 Timesheet Edit Form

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

## 11. Notification UI

### 11.1 Notification Bell (Header)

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

### 11.2 Toast Notifications

Real-time events trigger toast notifications (bottom-right):

```
┌────────────────────────────┐
│ ℹ️ Schedule Updated         │
│ A shift was added to your  │
│ schedule for Thursday.     │
│              [View] [Close] │
└────────────────────────────┘
```

### 11.3 Announcement Banners

Urgent announcements display as a dismissible banner at the top of the page:

```
┌─────────────────────────────────────────────────────────┐
│ ⚠️ URGENT: Store closing early today due to weather.    │  [×]
│ All shifts after 3pm are cancelled. —Manager            │
└─────────────────────────────────────────────────────────┘
```

---

## 12. Messaging & Communication UI

### 12.1 Message Layout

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

### 12.2 Newsfeed Layout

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

## 13. Time Tracking & Timesheets UI

### 13.1 Clock Widget (Employee)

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

### 13.2 Timesheet View (Manager)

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

## 14. Reports & Exports UI

### 14.1 Report Dashboard

```
┌──────────────────────────────────────────────────────────┐
│ Reports                                                   │
├──────────────────────────────────────────────────────────┤
│ ┌────────────────┐ ┌────────────────┐ ┌────────────────┐ │
│ │ 💰 Labor Cost  │ │ 📊 Payroll     │ │ 👤 Attendance  │ │
│ │                │ │                │ │                │ │
│ │ ██████████     │ │ $24,500        │ │ 96.2%          │ │
│ │ $12,400/wk    │ │ This period    │ │ On-time rate   │ │
│ │ ▲ 3.2%        │ │ ▲ $800 vs last │ │ ▼ 1.1%        │ │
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

### 14.2 Export Flow

1. User selects report type + date range + filters
2. Click "Export CSV" or "Export PDF"
3. If data is small → instant client-side download
4. If data is large → async job; user gets notification when ready with download link

---

## 15. Accessibility

### 15.1 WCAG 2.1 AA Compliance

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

### 15.2 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `←` / `→` | Navigate to previous/next week |
| `N` | New shift (in schedule view) |
| `P` | Publish schedule |
| `Esc` | Close panel/modal |
| `F` | Focus filter bar |
| `/` | Focus search |

---

## 16. Performance Optimization

### 16.1 Strategies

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

### 16.2 Performance Targets

| Metric | Target |
|--------|--------|
| LCP (Largest Contentful Paint) | < 2.5s |
| FID (First Input Delay) | < 100ms |
| CLS (Cumulative Layout Shift) | < 0.1 |
| Schedule load (100 employees, 1 week) | < 1s |
| Shift drag-and-drop feedback | < 50ms |
| Message send → appear | < 200ms |

---

## 17. Traceability Matrix

| Page / Feature | SRS Requirements | Backend API Endpoints |
|---------------|-----------------|----------------------|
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
| Clock In/Out | FR-TIME-001 | POST /time-entries/clock-in, clock-out |
| Timesheets | FR-TIME-003, 005 | GET /timesheets, POST .../approve |
| Attendance | FR-TIME-009-013 | GET /dashboard/manager |
| Leave Requests | FR-SCHED-007, FR-PTO-001 | GET/POST /leave-requests |
| PTO Balances | FR-PTO-002 | GET /my/pto-balances |
| Messaging | FR-COMM-001, 002, 005 | GET/POST /conversations, /messages |
| Newsfeed | FR-COMM-003, 006 | GET/POST /newsfeed-pages, /posts |
| Announcements | FR-COMM-004 | GET/POST /announcements |
| Tasks | FR-TASK-001, 002 | GET/POST /tasks, /task-templates |
| Documents | FR-DOC-001, 002 | GET/POST /employees/{id}/documents |
| Labor Reports | FR-LABOR-001-008 | GET /labor-costs, /budgets |
| Payroll Reports | FR-REPORT-001 | GET /reports/payroll |
| Attendance Reports | FR-REPORT-004 | GET /reports/attendance |
| Settings (Locations) | FR-SCHED-017 | GET/POST /locations |
| Settings (Notifications) | — | GET/PATCH /notification-preferences |
| Settings (Integrations) | FR-INT-001-007 | GET/POST /integrations |

---

*End of Frontend Scope Document*  
*Version 1.0 — March 23, 2026*
