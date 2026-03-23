# Mobile Scope Document
# Restaurant Shift Scheduling System — Flutter App (iOS & Android)

> **📱 Future Phase Notice:** Mobile app development is planned for a subsequent phase. 
> The primary focus is currently on the backend API and frontend web dashboard. 
> This document captures the target mobile experience for reference and planning purposes.
> All features described will be built on top of the APIs developed in the current phase.

**Version:** 1.2  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-002, sched-2026-004  

---

## Table of Contents

1. [Overview & Design Philosophy](#1-overview--design-philosophy)
2. [Technology Stack](#2-technology-stack)
3. [Screen Inventory & Navigation](#3-screen-inventory--navigation)
4. [Authentication Flow](#4-authentication-flow)
5. [Schedule Screens](#5-schedule-screens)
6. [Time Tracking Screens](#6-time-tracking-screens)
7. [Communication Screens](#7-communication-screens)
8. [Tasks & Documents Screens](#8-tasks--documents-screens)
9. [Notification System](#9-notification-system)
10. [Offline Capabilities](#10-offline-capabilities)
11. [Location Services & Geofencing](#11-location-services--geofencing)
12. [Platform-Specific Considerations](#12-platform-specific-considerations)
13. [State Management Architecture](#13-state-management-architecture)
14. [API Integration](#14-api-integration)
15. [Performance & Optimization](#15-performance--optimization)
16. [Accessibility](#16-accessibility)
17. [Traceability Matrix](#17-traceability-matrix)

---

## 1. Overview & Design Philosophy

### 1.1 Purpose

The Flutter mobile app serves as the **mobile companion to the web dashboard** for the **Restaurant Shift Scheduling System**. It provides the **primary on-the-go interface for restaurant employees** (servers, hosts, bartenders, line cooks, etc.) and a **lightweight management tool for restaurant managers**. It focuses on:

- Viewing personal schedules and station/section assignments
- Clock in/out (with GPS/geofencing)
- Shift swaps and availability management
- Side work checklists and task completion
- Certification tracking and training progress
- Messaging and communication
- Push notification handling

### 1.2 Design Principles

| Principle | Description |
|-----------|-------------|
| **Mobile-first actions** | Prioritize one-handed, quick interactions (clock in/out is 1 tap) |
| **Consistent styling** | Match existing web dashboard design system (colors, typography, spacing) |
| **Offline resilience** | Core features work without connectivity (schedule viewing, task checklists) |
| **Low battery impact** | Efficient GPS usage; no persistent background polling |
| **Fast startup** | Cold start < 2 seconds; cached data shown immediately |

### 1.3 Target Users

| Role | Primary Use Cases |
|------|-------------------|
| Employee (Server, Host, Bartender, Line Cook, etc.) | View schedule, view station/section assignment, clock in/out, swap shifts, complete side work, message, view certifications |
| Manager (GM, Kitchen Manager, FOH Manager) | View team schedule, approve swaps, approve timesheets, post announcements, time clock kiosk mode, review side work completion |

---

## 2. Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | Flutter | 3.x |
| Language | Dart | 3.x |
| State Management | Riverpod (with code generation) | 2.x |
| Navigation | go_router | — |
| HTTP | dio | — |
| WebSocket | pusher_channels_flutter | — |
| Local Storage | drift (SQLite) / hive | — |
| Push Notifications | firebase_messaging + firebase_core | — |
| Location | geolocator + geocoding | — |
| Geofencing | geofencing_api or custom (geolocator-based) | — |
| Camera | camera / image_picker | — |
| Charts | fl_chart | — |
| Date Handling | intl | — |
| File Handling | file_picker, open_file | — |
| Deep Linking | app_links / uni_links | — |
| Testing | flutter_test, mockito, integration_test | — |

---

## 3. Screen Inventory & Navigation

### 3.1 Bottom Tab Navigation

```
┌────────────────────────────────────────────┐
│                                            │
│              [Screen Content]               │
│                                            │
├──────┬──────┬──────┬──────┬──────┬────────┤
│  📅  │  ⏱  │  📨  │  ✅  │  ☰   │        │
│ Sched│ Clock│  Msgs│ Tasks│ More │        │
└──────┴──────┴──────┴──────┴──────┴────────┘
```

### 3.2 Complete Screen Inventory

```
Authentication
├── /login                    # Email + password login (calls pizzasys /auth/login)
└── /pin-setup                # PIN setup for kiosk mode

Schedule
├── /schedule                 # My Schedule (weekly view) [TAB 1]
├── /schedule/day/{date}      # Day detail view
├── /schedule/shift/{id}      # Shift detail
├── /schedule/available       # Available/Open shifts
├── /schedule/swap            # My swap requests
├── /schedule/swap/create     # Create swap request
├── /schedule/unavailability  # My unavailability
├── /schedule/unavailability/add  # Add unavailability
├── /schedule/time-off        # My time-off requests
├── /schedule/time-off/request # New time-off request

Time Tracking
├── /clock                    # Clock In/Out screen [TAB 2]
├── /clock/break              # Break management
├── /clock/kiosk              # Kiosk mode (shared device)
├── /clock/history            # My time entry history
├── /timesheets               # My Timesheets
├── /timesheets/{period}      # Timesheet detail

Communication
├── /messages                 # Conversations list [TAB 3]
├── /messages/{id}            # Conversation view
├── /messages/new             # New conversation
├── /newsfeed                 # Newsfeed pages
├── /newsfeed/{pageId}        # Newsfeed page + posts
├── /announcements            # Announcements list
├── /announcements/{id}       # Announcement detail

Tasks
├── /tasks                    # My tasks [TAB 4]
├── /tasks/{id}               # Task detail + checklist

More Menu
├── /more                     # More options [TAB 5]
├── /profile                  # My profile
├── /profile/tenure           # Tenure info + milestone badges [FR-EXCEL-008] ← NEW
├── /profile/safety-score     # Safety score display [FR-EXCEL-007] ← NEW
├── /profile/recognition      # My recognition letters [FR-EXCEL-017] ← NEW
├── /profile/uniform          # Uniform tracking status [FR-EXCEL-006] ← NEW
├── /profile/availability-pref  # Set availability preference (OA/AM/PM/SS) [FR-EXCEL-005] ← NEW
├── /cross-training           # My cross-training progress [FR-EXCEL-009] ← NEW
├── /cross-training/{stationId}  # Station training detail [FR-EXCEL-009] ← NEW
├── /certifications           # Certification Wallet
├── /certifications/upload    # Upload new certification
├── /training                 # Training Progress
├── /documents                # My documents
├── /documents/{id}           # Document viewer
├── /notifications            # All notifications
├── /notifications/settings   # Notification preferences
├── /settings                 # App settings (theme, language)
├── /tip-pool                 # Tip Pool Info
├── /calendar-sync            # Calendar sync settings
└── /about                    # App info, version

Schedule (additional)
└── /schedule/print-share     # Shareable/printable schedule (PDF export or share sheet) [FR-EXCEL-019] ← NEW

Manager Screens (if role = manager/admin)
├── /manager/schedule         # Team schedule view
├── /manager/schedule/shift/create  # Create shift for team
├── /manager/approvals        # Pending approvals hub
│   ├── /swaps                # Swap approvals
│   ├── /time-off             # Time-off approvals
│   └── /timesheets           # Timesheet approvals
├── /manager/attendance       # Who's working now
├── /manager/cross-training   # Team cross-training matrix (mobile grid) [FR-EXCEL-009] ← NEW
├── /manager/recognition/create  # Issue recognition letter [FR-EXCEL-017] ← NEW
├── /manager/hours-variance   # Hours wanted vs given overview [FR-EXCEL-014] ← NEW
├── /manager/announcements/create  # Create announcement
└── /manager/kiosk            # Enable kiosk mode
```

### 3.3 Navigation Behavior

- Bottom tabs persist across screens; tab state preserved
- Deep links open specific screens directly (from push notifications)
- Back button follows natural stack; long-press goes to tab root
- Manager screens accessible via "More" tab or top-level banner

---

## 4. Authentication Flow

### 4.1 Login Flow

```
App Launch
  ├── Check stored Bearer token → call pizzasys GET /api/v1/auth/me → Valid? → Home Screen
  ├── Token invalid/expired (401)? → Login Screen
  └── No stored token → Login Screen

Login Screen
  └── Email + Password fields → POST pizzasys /api/v1/auth/login
       Body: { email, password, client_type: 'mobile',
               device: { device_id, platform, model, os_version, app_version },
               fcm_token: '...' }
       └── Receive Bearer token → Store in flutter_secure_storage → Home Screen

Password Reset
  └── "Forgot password?" → POST pizzasys /api/v1/auth/forgot-password
       └── OTP sent to email → Verify OTP → Reset password via pizzasys
```

### 4.2 Token Storage

```
iOS:  Keychain (via flutter_secure_storage)
Android: EncryptedSharedPreferences (via flutter_secure_storage)

Stored:
  - bearer_token (issued by pizzasys, 3-day expiry)
  - user_id
  - org_id
```

### 4.3 Kiosk Mode Authentication

For shared devices (break room tablet):

```
1. Manager enables Kiosk Mode (authenticates with manager credentials via pizzasys)
2. App locks into Clock In/Out screen
3. Individual employees authenticate via:
   a. 4-6 digit PIN (stored as hash)
4. After clock action → returns to PIN entry (no persistent session)
5. Manager PIN to exit kiosk mode
```

---

## 5. Schedule Screens

### 5.1 My Schedule (Weekly View)

```
┌──────────────────────────────────┐
│ My Schedule                 🔔 (3)│
│ ◄ Mar 23 - 29, 2026 ►           │
├──────────────────────────────────┤
│                                  │
│ MON, Mar 23                      │
│ ┌────────────────────────────┐   │
│ │ 🟦 Server @ Downtown  [X1] │   │
│ │ 9:00 AM - 5:00 PM (8h)    │   │
│ │ Break: 12:00 - 12:30      │   │
│ │ Tasks: 2 pending           │   │
│ └────────────────────────────┘   │
│                                  │
│ TUE, Mar 24                      │
│ ┌────────────────────────────┐   │
│ │ 🟩 No shift scheduled      │   │
│ └────────────────────────────┘   │
│                                  │
│ WED, Mar 25                      │
│ ┌────────────────────────────┐   │
│ │ 🟦 Server @ Downtown [X1/2]│   │
│ │ 10:00 AM - 6:00 PM (8h)   │   │
│ └────────────────────────────┘   │
│                                  │
│ This Week: 32h  |  Next: Today   │
│ [📤 Share/Print Schedule]        │
├──────────────────────────────────┤
│ 📅 Sched  ⏱ Clock  📨 Msgs  ... │
└──────────────────────────────────┘
```

**Features:**
- Swipe left/right to navigate weeks
- Pull-to-refresh
- Tap shift card → shift detail screen
- Offline: cached schedule displayed with "Last updated" indicator
- Color-coded by position
- Shift type badge displayed on each shift card (X1, X2, X3, X4, or composite codes like X1/2) [FR-EXCEL-001]
- Configurable week start day — week navigation respects org-level setting (e.g., Tue→Mon) [FR-EXCEL-015]
- Share/Print button opens `/schedule/print-share` for PDF export or native share sheet [FR-EXCEL-019]

### 5.2 Shift Detail Screen

```
┌──────────────────────────────────┐
│ ← Shift Details                  │
├──────────────────────────────────┤
│                                  │
│ 🟦 Server            Shift: [X1] │
│ Monday, March 23, 2026           │
│ 9:00 AM - 5:00 PM (8 hours)     │
│                                  │
│ 📍 Downtown Branch               │
│    123 Main St, City            │
│    [Open in Maps]                │
│                                  │
│ ☕ Break                          │
│    12:00 PM - 12:30 PM (30 min) │
│                                  │
│ 📝 Notes                         │
│    Opening shift. Prep checklist │
│    before first customer.        │
│                                  │
│ ✅ Tasks (2)                      │
│    □ Opening Checklist           │
│    □ Inventory Count             │
│                                  │
│ ──────────────────────────────── │
│                                  │
│ [🔄 Request Swap]   [🏖 Request Off]│
│                                  │
└──────────────────────────────────┘
```

- Shift type badge (e.g., X1, X2/3) displayed next to position name [FR-EXCEL-001]

### 5.3 Available Shifts Screen

```
┌──────────────────────────────────┐
│ ← Available Shifts               │
├──────────────────────────────────┤
│ Filter: [All Locations ▾]        │
│ [All Positions ▾]                │
├──────────────────────────────────┤
│                                  │
│ THU, Mar 26                      │
│ ┌────────────────────────────┐   │
│ │ 🟨 Cook @ Downtown         │   │
│ │ 2:00 PM - 10:00 PM (8h)   │   │
│ │ $120 estimated             │   │
│ │ 3 applicants               │   │
│ │             [Apply Now ►]  │   │
│ └────────────────────────────┘   │
│                                  │
│ FRI, Mar 27                      │
│ ┌────────────────────────────┐   │
│ │ 🟦 Server @ Uptown         │   │
│ │ 9:00 AM - 3:00 PM (6h)    │   │
│ │ $90 estimated              │   │
│ │ 0 applicants               │   │
│ │             [Apply Now ►]  │   │
│ └────────────────────────────┘   │
│                                  │
└──────────────────────────────────┘
```

### 5.4 Shift Swap Flow

```
Step 1: Select Swap Target
┌──────────────────────────────────┐
│ ← Request Shift Swap             │
├──────────────────────────────────┤
│ Your Shift:                      │
│ 🟦 Server @ Downtown             │
│ Mon Mar 23, 9:00 AM - 5:00 PM   │
├──────────────────────────────────┤
│ Select a shift to swap with:     │
│                                  │
│ ┌────────────────────────────┐   │
│ │ Jane D. — Tue Mar 24       │   │
│ │ Server @ Downtown           │   │
│ │ 9:00 AM - 5:00 PM          │   │
│ │              [Select ►]    │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ John S. — Wed Mar 25       │   │
│ │ Cook @ Downtown             │   │
│ │ 10:00 AM - 6:00 PM         │   │
│ │              [Select ►]    │   │
│ └────────────────────────────┘   │
└──────────────────────────────────┘

Step 2: Confirm & Submit
┌──────────────────────────────────┐
│ Confirm Swap Request             │
│                                  │
│ You give: Mon 3/23 9-5 (Server) │
│ You get:  Tue 3/24 9-5 (Server) │
│ Swap with: Jane D.              │
│                                  │
│ Note: (optional message)         │
│ ┌────────────────────────────┐   │
│ │                            │   │
│ └────────────────────────────┘   │
│                                  │
│ [Submit Swap Request]            │
└──────────────────────────────────┘
```

### 5.5 Unavailability Management

```
┌──────────────────────────────────┐
│ ← My Unavailability             │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ 📅 Every Tuesday            │   │
│ │ Recurring — 2:00 - 6:00 PM │   │
│ │ Class schedule              │   │
│ │           [Edit] [Delete]  │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 📅 Apr 5-7                  │   │
│ │ One-time — All Day          │   │
│ │ Family event                │   │
│ │           [Edit] [Delete]  │   │
│ └────────────────────────────┘   │
│                                  │
│     [+ Add Unavailability]       │
└──────────────────────────────────┘
```

### 5.6 Time-Off Request

```
┌──────────────────────────────────┐
│ ← Request Time Off               │
├──────────────────────────────────┤
│                                  │
│ Type: [Vacation ▾]               │
│                                  │
│ Start Date: [Apr 14, 2026]     │
│ End Date:   [Apr 18, 2026]     │
│                                  │
│ Duration: 5 days (40 hours)     │
│                                  │
│ PTO Balance: 56 hours remaining │
│ After request: 16 hours remaining│
│                                  │
│ Notes:                           │
│ ┌────────────────────────────┐   │
│ │ Spring break trip          │   │
│ └────────────────────────────┘   │
│                                  │
│ [Submit Request]                 │
└──────────────────────────────────┘
```

---

## 6. Time Tracking Screens

### 6.1 Clock In/Out (Primary)

```
┌──────────────────────────────────┐
│ Time Clock                 STATUS│
├──────────────────────────────────┤
│                                  │
│        Current Time: 8:57 AM     │
│                                  │
│  Today's Shift:                  │
│  Server @ Downtown Branch        │
│  9:00 AM - 5:00 PM              │
│                                  │
│                                  │
│        ┌────────────────┐        │
│        │                │        │
│        │   CLOCK IN     │        │  ← Large circular button
│        │                │        │     (green pulsing glow)
│        └────────────────┘        │
│                                  │
│  📍 Location verified ✅          │
│  Downtown Branch (32m away)      │
│                                  │
│                                  │
│ Today: 0h 0m                     │
│ This week: 24h (Mon-Wed)         │
│                                  │
├──────────────────────────────────┤
│ 📅 Sched  ⏱ Clock  📨 Msgs  ... │
└──────────────────────────────────┘
```

**After Clocking In:**

```
┌──────────────────────────────────┐
│ Time Clock              🟢 ON    │
├──────────────────────────────────┤
│                                  │
│      ⏱ Working: 3h 42m          │
│      Since 9:02 AM              │
│                                  │
│  Server @ Downtown Branch        │
│  9:00 AM - 5:00 PM              │
│                                  │
│  ┌──────────┐  ┌──────────┐     │
│  │ ☕ START  │  │ ⏹ CLOCK  │     │
│  │  BREAK   │  │   OUT    │     │
│  └──────────┘  └──────────┘     │
│                                  │
│  Breaks taken: 0/1              │
│  Scheduled break: 12:00-12:30   │
│                                  │
│ Today: 3h 42m (ongoing)          │
│ This week: 27h 42m               │
│                                  │
├──────────────────────────────────┤
│ 📅 Sched  ⏱ Clock  📨 Msgs  ... │
└──────────────────────────────────┘
```

**During Break:**

```
┌──────────────────────────────────┐
│ Time Clock             ☕ BREAK  │
├──────────────────────────────────┤
│                                  │
│      ☕ On Break: 12m            │
│      Break started: 12:05 PM    │
│      Break type: Meal (30 min)  │
│                                  │
│        ┌────────────────┐        │
│        │                │        │
│        │  END BREAK     │        │  ← Orange button
│        │                │        │
│        └────────────────┘        │
│                                  │
│  ⏰ Break time remaining: 18m    │
│                                  │
└──────────────────────────────────┘
```

### 6.2 Geofencing Enforcement

```
When clock-in attempted outside geofence:

┌──────────────────────────────────┐
│ ⚠️ Outside Work Area             │
├──────────────────────────────────┤
│                                  │
│  You appear to be outside the    │
│  work area for Downtown Branch.  │
│                                  │
│  Your location: 450m away        │
│  Allowed radius: 200m            │
│                                  │
│  [Map showing user vs geofence]  │
│                                  │
│  [Try Again]  [Cancel]           │
│                                  │
│  If you believe this is an error │
│  contact your manager.           │
└──────────────────────────────────┘
```

### 6.3 Kiosk Mode

```
┌──────────────────────────────────┐
│     Downtown Branch — Kiosk      │
│        🕐 12:45 PM               │
├──────────────────────────────────┤
│                                  │
│     Enter your PIN to clock      │
│     in or out:                   │
│                                  │
│       ┌─┐ ┌─┐ ┌─┐ ┌─┐          │
│       │●│ │●│ │●│ │○│          │
│       └─┘ └─┘ └─┘ └─┘          │
│                                  │
│       ┌───┬───┬───┐             │
│       │ 1 │ 2 │ 3 │             │
│       ├───┼───┼───┤             │
│       │ 4 │ 5 │ 6 │             │
│       ├───┼───┼───┤             │
│       │ 7 │ 8 │ 9 │             │
│       ├───┼───┼───┤             │
│       │ ⬅ │ 0 │ ✓ │             │
│       └───┴───┴───┘             │
│                                  │
│  Manager: Exit Kiosk Mode        │
└──────────────────────────────────┘

After PIN validation:
┌──────────────────────────────────┐
│  ✅ Welcome, Jane!               │
│                                  │
│  [CLOCK IN]    [CLOCK OUT]       │
│                                  │
│  Status: Not clocked in          │
│  Shift: 1:00 PM - 9:00 PM       │
│                                  │
│  (Auto-returns to PIN in 30s)    │
└──────────────────────────────────┘
```

### 6.4 My Timesheets

```
┌──────────────────────────────────┐
│ ← My Timesheets                  │
├──────────────────────────────────┤
│ Date Range: Mar 17-30 ◄ ►        │
│ Status: ⏳ Pending Approval       │
├──────────────────────────────────┤
│                                  │
│ Mon, Mar 17                      │
│ In: 9:02 AM  Out: 5:05 PM       │
│ Break: 30m  | Total: 7h 33m     │
│                                  │
│ Tue, Mar 18                      │
│ In: 8:58 AM  Out: 5:01 PM       │
│ Break: 30m  | Total: 7h 33m     │
│                                  │
│ Wed, Mar 19                      │
│ —No entry—                       │
│                                  │
│ ...                              │
│                                  │
├──────────────────────────────────┤
│ Regular: 36h | OT: 0h            │
│ Total: 36h                       │
└──────────────────────────────────┘
```

---

## 7. Communication Screens

### 7.1 Conversations List

```
┌──────────────────────────────────┐
│ Messages                    ✏️    │
├──────────────────────────────────┤
│ 🔍 Search conversations...       │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ 👥 Team Chat          2:30p│   │
│ │ ● Jane: Can someone cover..│   │  ← Unread (bold + dot)
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 👤 Jane Doe          1:15p│   │
│ │   Thanks for covering!     │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 👤 Manager           11:00a│  │
│ │   Your schedule is updated │   │
│ └────────────────────────────┘   │
│                                  │
├──────────────────────────────────┤
│ 📅 Sched  ⏱ Clock  📨 Msgs  ... │
└──────────────────────────────────┘
```

### 7.2 Conversation View

```
┌──────────────────────────────────┐
│ ← Team Chat (5)           ⓘ     │
├──────────────────────────────────┤
│                                  │
│ Jane D.             2:30 PM      │
│ ┌────────────────────────┐       │
│ │ Can someone cover my   │       │
│ │ shift on Friday?       │       │
│ └────────────────────────┘       │
│                                  │
│              You     2:32 PM     │
│       ┌────────────────────────┐ │
│       │ I can do it! What time?│ │
│       └────────────────────────┘ │
│                                  │
│ Jane D.             2:33 PM      │
│ ┌────────────────────────┐       │
│ │ 9AM-5PM. I'll submit   │       │
│ │ the swap. Thanks! 🙏    │       │
│ └────────────────────────┘       │
│                                  │
│ Jane is typing...                │
│                                  │
├──────────────────────────────────┤
│ ┌─────────────────────┐ 📎 😊 ▶ │
│ │ Type a message...   │          │
│ └─────────────────────┘          │
└──────────────────────────────────┘
```

**Features:**
- Real-time message delivery via WebSocket
- Typing indicators
- Image/file attachments
- GIF picker
- Read receipts (last read indicator)
- Scroll to unread divider on open

### 7.3 Newsfeed

```
┌──────────────────────────────────┐
│ ← Newsfeed                       │
├──────────────────────────────────┤
│ [Company News] [Kitchen] [Safety]│
├──────────────────────────────────┤
│                                  │
│ 📌 Manager Notice       Mar 22   │
│ New cleaning protocol starts     │
│ Monday. Please review guide.     │
│ 💬 3    👁 12              │
│                                  │
│ ─────────────────────────────    │
│                                  │
│ Jane D.                 Mar 21   │
│ Amazing team effort! Record      │
│ sales last weekend! 🎉           │
│ 💬 5    👁 18              │
│                                  │
│ ─────────────────────────────    │
└──────────────────────────────────┘
```

### 7.4 Announcements

```
┌──────────────────────────────────┐
│ ← Announcements                  │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ ⚠️ URGENT                   │   │
│ │ Store closing at 3 PM      │   │
│ │ today for maintenance.     │   │
│ │ All shifts after 3 PM      │   │
│ │ are cancelled.             │   │
│ │                  Mar 23    │   │
│ │           [Mark as Read]   │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ New menu items available   │   │
│ │ Training sessions on Mon...│   │
│ │               ✅ Read       │   │
│ └────────────────────────────┘   │
│                                  │
└──────────────────────────────────┘
```

---

## 8. Tasks & Documents Screens

### 8.1 My Tasks

```
┌──────────────────────────────────┐
│ Tasks                            │
├──────────────────────────────────┤
│ TODAY — Mon, Mar 23              │
│                                  │
│ Opening Checklist (9:00 AM)      │
│ ┌────────────────────────────┐   │
│ │ ☑ Turn on lights           │   │
│ │ ☑ Check register           │   │
│ │ ☐ Stock napkins            │   │
│ │ ☐ Set tables (patio)       │   │
│ │ ☐ Sweep entrance           │   │
│ │                 3/5 done   │   │
│ └────────────────────────────┘   │
│                                  │
│ Inventory Count (before close)   │
│ ┌────────────────────────────┐   │
│ │ ☐ Count beverages          │   │
│ │ ☐ Count supplies           │   │
│ │ ☐ Submit to manager        │   │
│ │                 0/3 done   │   │
│ └────────────────────────────┘   │
│                                  │
│ UPCOMING                         │
│ Wed, Mar 25 — Weekly Deep Clean  │
│ Fri, Mar 27 — Safety Inspection  │
│                                  │
├──────────────────────────────────┤
│ 📅 Sched  ⏱ Clock  📨 Msgs  ✅  │
└──────────────────────────────────┘
```

**Features:**
- Tap checkbox → toggle task item (optimistic + API call)
- Progress bar per task
- Task items work offline (sync on reconnect)
- Completed tasks visually crossed out

### 8.2 My Documents

```
┌──────────────────────────────────┐
│ ← My Documents                   │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ 📄 Food Handler License    │   │
│ │ Expires: Jun 15, 2026      │   │
│ │ Status: ✅ Active           │   │
│ │           [View] [Download] │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 📄 CPR Certification       │   │
│ │ Expires: Feb 28, 2027      │   │
│ │ Status: ✅ Active           │   │
│ │           [View] [Download] │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 📄 Alcohol Server Cert     │   │
│ │ Expires: Mar 01, 2026      │   │
│ │ Status: ⚠️ Expired          │   │
│ │           [View] [Renew]   │   │
│ └────────────────────────────┘   │
│                                  │
└──────────────────────────────────┘
```

---

## 8.3 Restaurant-Specific Screens

### 8.3.1 My Station/Section View

Shows which station (BOH) or section (FOH) you're assigned to for the current shift.

```
┌──────────────────────────────────┐
│ ← My Station / Section           │
├──────────────────────────────────┤
│                                  │
│ Today's Shift: 11 AM - 7 PM     │
│ Position: Server (FOH)           │
│                                  │
│ YOUR SECTION: Section B          │
│ ┌────────────────────────────┐   │
│ │   [11] [12] [13] [14]     │   │ ← Table map
│ │   [15] [16]               │   │
│ └────────────────────────────┘   │
│ Tables: 11-16 (6 tables)        │
│                                  │
│ ALSO WORKING YOUR AREA:         │
│ ┌────────────────────────────┐   │
│ │ 👤 Jane D. — Busser        │   │
│ │ 👤 Mike R. — Food Runner   │   │
│ └────────────────────────────┘   │
│                                  │
│ BOH Support:                     │
│ ┌────────────────────────────┐   │
│ │ 🍳 Grill: Carlos M.        │   │
│ │ 🍳 Sauté: Lisa K.          │   │
│ │ 🍳 Expo: Manager Tom       │   │
│ └────────────────────────────┘   │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Visual layout of assigned section with table numbers
- Quick view of teammates working your area
- BOH station assignments for kitchen awareness
- Updates in real-time if section assignment changes mid-shift

### 8.3.2 Side Work Checklist (Mobile)

```
┌──────────────────────────────────┐
│ ← Side Work                      │
├──────────────────────────────────┤
│ Shift: 11 AM - 7 PM (Server)    │
│ Status: 2/6 complete             │
│ ▓▓▓▓▓▓░░░░░░░░░░░░░░ 33%       │
├──────────────────────────────────┤
│                                  │
│ PRE-SHIFT                        │
│ ☑ Polish silverware (Section B)  │
│ ☑ Stock condiments               │
│ ☐ Wipe down tables               │
│                                  │
│ POST-SHIFT                       │
│ ☐ Sweep section                  │
│ ☐ Restock napkins/straws         │
│ ☐ Clean server station     📷   │ ← Photo proof required
│                                  │
│ [📷 Take Photo for Proof]        │
│                                  │
│ All tasks done → Manager         │
│ notified automatically           │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Pull up side work tasks for current shift
- Tap to mark complete (works offline, syncs on reconnect)
- Photo proof option for cleaning/setup tasks
- Manager notification when all tasks are marked done
- Pre-shift and post-shift task grouping

### 8.3.3 Certification Wallet

```
┌──────────────────────────────────┐
│ ← My Certifications              │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ 🟢 Food Handler Card       │   │
│ │ Issued: Jan 10, 2025       │   │
│ │ Expires: Jan 10, 2028      │   │
│ │ Status: ✅ Active           │   │
│ │         [View] [Download]  │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 🟡 TIPS Alcohol Cert       │   │
│ │ Issued: Mar 15, 2024       │   │
│ │ Expires: May 15, 2026      │   │
│ │ Status: ⚠️ Expiring Soon    │   │
│ │ ⏰ 53 days remaining        │   │
│ │         [View] [Renew]     │   │
│ └────────────────────────────┘   │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 🔴 ServSafe Manager        │   │
│ │ Expires: Feb 01, 2026      │   │
│ │ Status: ❌ Expired          │   │
│ │         [View] [Renew]     │   │
│ └────────────────────────────┘   │
│                                  │
│ [+ Upload New Certification]     │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- View all certifications with expiry dates and status
- Upload new certification photo/document via camera or file picker
- Push notifications when cert is expiring (30/60/90 days out)
- Color-coded status: green (active), yellow (expiring soon), red (expired)

### 8.3.4 Training Progress

```
┌──────────────────────────────────┐
│ ← Training Progress              │
├──────────────────────────────────┤
│                                  │
│ CURRENT POSITIONS                │
│                                  │
│ Server (FOH)         ✅ Complete  │
│ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ 100%     │
│                                  │
│ Bartender (FOH)      📋 In Progress│
│ ▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░░░ 60%      │
│ ☑ Well drinks                    │
│ ☑ Beer/wine service              │
│ ☑ Register operations            │
│ ☐ Cocktail recipes               │
│ ☐ Inventory management           │
│                                  │
│ UPCOMING TRAINING SHIFTS         │
│ ┌────────────────────────────┐   │
│ │ Bartender Training          │   │
│ │ Thu Mar 26, 2-5 PM          │   │
│ │ Trainer: Lisa K.            │   │
│ └────────────────────────────┘   │
│                                  │
│ [Request Training for New Position]│
│                                  │
└──────────────────────────────────┘
```

**Features:**
- View training checklist per position
- See upcoming training shifts
- Request training for new positions/stations
- Progress tracking with visual indicators

### 8.3.5 My Cross-Training Progress ← NEW [FR-EXCEL-009]

Shows per-station proficiency levels (1–5) for the logged-in employee. Links to station detail for each trained station.

```
┌──────────────────────────────────┐
│ ← My Cross-Training              │
├──────────────────────────────────┤
│                                  │
│ Overall Progress: 3/5 stations   │
│ [████████████░░░░░░░░] 60%       │
│                                  │
│ ┌────────────────────────────┐   │
│ │ 🟩 Operations (OP)  ★★★★☆ │   │
│ │ Certified: Jan 15, 2026    │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 🟩 Makeline (M)     ★★★☆☆ │   │
│ │ Certified: Feb 20, 2026    │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 🟩 Line (L)         ★★★★★ │   │
│ │ Certified: Dec 01, 2025    │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 🟥 Cut (C)          Not    │   │
│ │                    trained  │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 🟥 Delivery (D)     Not    │   │
│ │                    trained  │   │
│ └────────────────────────────┘   │
└──────────────────────────────────┘
```

**Features:**
- Overall progress bar showing fraction of stations trained
- Each station card shows proficiency level as star rating (1–5 scale)
- Green cards = trained (proficiency ≥ 1); Red cards = not trained
- Tap a station card → `/cross-training/{stationId}` for detail (training dates, notes, upcoming training)
- Offline: cached for offline viewing
- Links from More tab under cross-training menu item

### 8.3.6 My Recognition ← NEW [FR-EXCEL-017]

Displays the employee's recognition/action letter history in reverse chronological order.

```
┌──────────────────────────────────┐
│ ← My Recognition                 │
├──────────────────────────────────┤
│                                  │
│ ┌────────────────────────────┐   │
│ │ 🌟 Great Job               │   │
│ │ Mar 15, 2026               │   │
│ │ "Excellent performance     │   │
│ │  during Friday rush"       │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ 👋 Welcome                  │   │
│ │ Jan 10, 2026               │   │
│ │ "Welcome to the team!"     │   │
│ └────────────────────────────┘   │
└──────────────────────────────────┘
```

**Features:**
- Recognition entries displayed as cards with type icon, date, and notes
- Letter types color-coded: positive (green), neutral (blue), negative/warning (orange/red)
- Read-only for employees; managers create entries via `/manager/recognition/create`
- Offline: recognition history cached for offline viewing
- Summary count badges per letter type at the top of the screen

### 8.3.7 Tenure & Milestone Badges ← NEW [FR-EXCEL-008]

Accessible from `/profile/tenure`. Shows tenure duration and earned milestone badges.

```
┌──────────────────────────────────┐
│ ← My Tenure                      │
├──────────────────────────────────┤
│                                  │
│ Hire Date: June 5, 2025          │
│ Tenure: 9 months, 18 days       │
│                                  │
│ MILESTONES EARNED                │
│ ┌────────────────────────────┐   │
│ │ 🏅 90 Days    — Sep 2025   │   │
│ │ 🏅 6 Months   — Dec 2025   │   │
│ └────────────────────────────┘   │
│                                  │
│ NEXT MILESTONE                   │
│ ┌────────────────────────────┐   │
│ │ 🎯 1 Year — Jun 2026       │   │
│ │    72 days away            │   │
│ └────────────────────────────┘   │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Auto-calculated tenure from hire_date
- Earned milestone badges with dates
- Next milestone countdown
- Milestone badges also appear as small icons next to employee name on schedule

### 8.3.8 Employee Profile Extensions ← NEW

The following sub-screens extend the existing `/profile` screen:

**Safety Score** (`/profile/safety-score`) [FR-EXCEL-007]:
- Current safety score displayed with scale indicator (e.g., 82/100)
- Score history chart (trend over last 6 months)
- Read-only for employees; managers update scores from web dashboard

**Uniform Tracking** (`/profile/uniform`) [FR-EXCEL-006]:
- Uniform issued status (Y/N) with issue date
- Shirt count and size
- Request replacement button (sends notification to manager)

**Availability Preference** (`/profile/availability-pref`) [FR-EXCEL-005]:
- Select preference code: OA (Open Availability), AM (Morning), PM (Evening), SS (Split Shift)
- Optional free-text notes field
- Save updates immediately via API
- Current preference shown as badge on schedule grid

### 8.3.9 Schedule Print/Share ← NEW [FR-EXCEL-019]

Accessible from `/schedule/print-share` via the share button on My Schedule.

```
┌──────────────────────────────────┐
│ ← Share Schedule                  │
├──────────────────────────────────┤
│                                  │
│ Week: Mar 23 - 29, 2026          │
│                                  │
│ FORMAT                           │
│ ○ PDF (for printing)             │
│ ● Image (for sharing)            │
│                                  │
│ INCLUDE                          │
│ ☑ Shift times                    │
│ ☑ Position                       │
│ ☑ Location                       │
│ ☐ Notes                          │
│                                  │
│ PREVIEW                          │
│ ┌────────────────────────────┐   │
│ │  Mon: 9AM-5PM Server [X1]  │   │
│ │  Tue: OFF                   │   │
│ │  Wed: 10AM-6PM Server[X1/2]│   │
│ │  ...                        │   │
│ └────────────────────────────┘   │
│                                  │
│ [📤 Share]     [🖨 Export PDF]    │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Generate shareable image or PDF of personal schedule
- iOS share sheet / Android share intent for sending via messaging apps
- PDF export for printing (optimized for standard paper sizes)
- Shift type codes included in export [FR-EXCEL-001]
- Only published schedules can be shared/exported

### 8.3.10 Manager: Cross-Training Matrix ← NEW [FR-EXCEL-009]

Simplified mobile grid for viewing team cross-training at a glance.

```
┌──────────────────────────────────┐
│ ← Team Cross-Training            │
├──────────────────────────────────┤
│ Filter: [All Positions ▾]        │
├──────────────────────────────────┤
│                                  │
│        OP  M   L   C   D        │
│ Emp A  ★4  ★3  ★5  --  --       │
│ Emp B  ★3  --  ★2  ★4  ★3       │
│ Emp C  --  ★5  ★4  ★3  --       │
│ Emp D  ★2  ★3  --  --  ★4       │
│                                  │
│ Legend: ★N = proficiency level   │
│         --  = not trained        │
│                                  │
│ Tap cell to view/edit detail     │
│                                  │
│ Coverage: OP 3/4 | M 3/4 |      │
│ L 3/4 | C 2/4 | D 2/4           │
│                                  │
│ [Export CSV]                     │
└──────────────────────────────────┘
```

**Features:**
- Compact matrix grid: rows = employees, columns = stations
- Proficiency level in each cell (1–5) or "--" for not trained
- Horizontal scroll for many stations; vertical scroll for many employees
- Tap cell → edit proficiency level (manager only)
- Filter by position or minimum proficiency
- Coverage summary row showing how many employees are trained per station
- Export to CSV for offline review

### 8.3.11 Manager: Issue Recognition ← NEW [FR-EXCEL-017]

Managers issue recognition/action letters to employees from mobile.

```
┌──────────────────────────────────┐
│ ← Issue Recognition               │
├──────────────────────────────────┤
│                                  │
│ Employee: [Select Employee ▾]    │
│                                  │
│ Letter Type:                     │
│ ○ 🌟 Great Job (G)               │
│ ○ 🙏 Thank You (O)               │
│ ○ 👋 Welcome (W)                  │
│ ○ 📋 Training Report (CDV)       │
│ ○ ⚠️ Performance Note (P)        │
│ ○ ⚠️ Attendance Note (A)         │
│ ○ 🚫 Suspension (SA)             │
│                                  │
│ Date: [Mar 23, 2026]            │
│                                  │
│ Notes:                           │
│ ┌────────────────────────────┐   │
│ │ (Enter recognition details)│   │
│ └────────────────────────────┘   │
│                                  │
│ [Submit Recognition]             │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Select employee from team roster
- Choose from predefined letter/recognition types
- Negative actions (Performance Note, Suspension) restricted to Admin/Manager with appropriate permission
- Recognition entries are append-only (cannot be deleted)
- Confirmation dialog before submitting

### 8.3.12 Manager: Hours Variance ← NEW [FR-EXCEL-014]

Overview of desired vs. actual scheduled hours across the team.

```
┌──────────────────────────────────┐
│ ← Hours Variance                  │
├──────────────────────────────────┤
│ Week: Mar 23 - 29                │
├──────────────────────────────────┤
│                                  │
│ ⚠️ Under-scheduled (3)            │
│ ┌────────────────────────────┐   │
│ │ Emp A: Want 40h | Got 32h  │   │
│ │ Deficit: -8h      ▼▼      │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ Emp B: Want 35h | Got 28h  │   │
│ │ Deficit: -7h      ▼▼      │   │
│ └────────────────────────────┘   │
│ ┌────────────────────────────┐   │
│ │ Emp C: Want 30h | Got 26h  │   │
│ │ Deficit: -4h      ▼        │   │
│ └────────────────────────────┘   │
│                                  │
│ ✅ On-target (5)  [Expand ▾]      │
│ ⬆️ Over-scheduled (1)  [Expand ▾] │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- Grouped by variance status: under-scheduled, on-target, over-scheduled
- Deficit severity indicators (single vs. double arrows)
- Tap employee → assign additional shifts
- Sorted by largest deficit first
- Week navigation to review historical variance

### 8.3.13 Tip Pool Summary

```
┌──────────────────────────────────┐
│ ← Tip Pool Info                  │
├──────────────────────────────────┤
│                                  │
│ YOUR ELIGIBILITY                 │
│ Status: ✅ Eligible               │
│ Pool Group: FOH Service Pool     │
│                                  │
│ CURRENT SHIFT (Today)            │
│ ┌────────────────────────────┐   │
│ │ Server @ Downtown           │   │
│ │ 11 AM - 7 PM                │   │
│ │ Pool: FOH Service Pool      │   │
│ │ Pool Members: 4 (2 servers, │   │
│ │   1 bartender, 1 busser)    │   │
│ └────────────────────────────┘   │
│                                  │
│ UPCOMING SHIFTS                  │
│ ┌────────────────────────────┐   │
│ │ Thu Mar 26: FOH Service Pool│   │
│ │ Fri Mar 27: FOH Service Pool│   │
│ └────────────────────────────┘   │
│                                  │
│ ℹ️ Tip pool details and          │
│ distribution are managed by      │
│ your manager.                    │
│                                  │
└──────────────────────────────────┘
```

**Features:**
- View tip pool eligibility status
- See tip pool group for current and upcoming shifts
- View pool members for each shift
- Information-only (actual tip processing is external)

---

## 8.4 Updated Screen Inventory Summary

```
Schedule Tab
├── My Schedule (weekly view)
│   ├── Shift type badges (X1–X4)     ←NEW [FR-EXCEL-001]
│   └── Configurable week start        ←NEW [FR-EXCEL-015]
├── Shift Detail
│   └── Shift type display             ←NEW
├── My Station/Section
├── Available Shifts
├── Swap Request
├── Request Time Off
└── Share/Print Schedule               ←NEW [FR-EXCEL-019]

Clock Tab
├── Clock In/Out
├── Active Shift (with station/section)
├── Break Timer
└── Side Work Checklist

Messages Tab
├── Conversations
├── Newsfeed
└── Announcements

Tasks Tab
├── My Tasks

More Tab
├── My Profile
│   ├── Tenure & Milestones            ←NEW [FR-EXCEL-008]
│   ├── Safety Score                   ←NEW [FR-EXCEL-007]
│   ├── Recognition History            ←NEW [FR-EXCEL-017]
│   ├── Uniform Tracking               ←NEW [FR-EXCEL-006]
│   └── Availability Preference        ←NEW [FR-EXCEL-005]
├── Cross-Training Progress            ←NEW [FR-EXCEL-009]
│   └── Station Detail                 ←NEW
├── Certifications
├── Training Progress
├── Availability
├── Tip Pool Info
├── Documents
├── Notification Preferences
└── Settings

Manager Tab (More → Manager)
├── Team Schedule
├── Create Shift
├── Approvals (Swaps / Time-Off / Timesheets)
├── Who's Working
├── Team Cross-Training Matrix         ←NEW [FR-EXCEL-009]
├── Issue Recognition                  ←NEW [FR-EXCEL-017]
├── Hours Variance                     ←NEW [FR-EXCEL-014]
├── Create Announcement
└── Kiosk Mode
```

---

## 9. Notification System

### 9.1 Push Notification Architecture

```
Backend Event
    ↓
Laravel Notification
    ↓
FCM Channel
    ↓
Firebase Cloud Messaging
    ↓
┌─────────┬─────────┐
│  APNs   │  FCM    │
│ (iOS)   │(Android)│
└─────────┴─────────┘
    ↓           ↓
Flutter App (firebase_messaging)
    ↓
┌─────────────────────────────────┐
│ Foreground → In-app banner/toast │
│ Background → System notification │
│ Terminated → System notification │
└─────────────────────────────────┘
```

### 9.2 Notification Categories & Actions

| Category | Notification | Actions |
|----------|-------------|---------|
| schedule | Schedule Published | View Schedule |
| shift | Shift Reminder | View Shift |
| shift_change | Shift Modified | View Shift |
| swap | Swap Request Received | Accept / Decline |
| swap | Swap Approved | View Schedule |
| time_off | Leave Request Response | View |
| message | New Message | Reply / View |
| announcement | New Announcement | View |
| task | Task Assigned | View Task |
| attendance | Late Arrival Alert | (manager) View |
| attendance | No Show Alert | (manager) View |
| document | Document Expiring | View Document |
| timesheet | Timesheet Approved | View |
| timesheet | Timesheet Pending | (manager) Review |
| certification | Certification Expiring in X Days | View Certification |
| sidework | Side Work Assigned for Shift | View Side Work |
| station | Station/Section Assignment Updated | View Station |
| training | Training Shift Reminder | View Training |
| peak_hour | Peak Hour Coverage Alert | (manager) View Schedule |
| cross_training | Cross-Training Proficiency Updated | View Cross-Training |
| recognition | New Recognition Letter Received | View Recognition |
| tenure | Milestone Reached | View Tenure |
| hours_variance | Hours Deficit Alert (2+ weeks) | (manager) View Variance |


### 9.3 Deep Linking from Notifications

```dart
// Notification payload includes:
{
  "type": "swap_request",
  "route": "/schedule/swap",
  "params": { "swap_id": "uuid" }
}

// App resolves route and navigates directly
// Works from terminated state (initial route) and background (navigation)
```

### 9.4 Notification Preferences Screen

```
┌──────────────────────────────────┐
│ ← Notification Preferences       │
├──────────────────────────────────┤
│                                  │
│ SCHEDULING                       │
│ Schedule Published    [Push ✅] [Email ✅]│
│ Shift Reminder        [Push ✅] [SMS ✅]│
│ Shift Changed         [Push ✅] [Email ☐]│
│                                  │
│ COMMUNICATION                    │
│ New Message           [Push ✅]        │
│ Announcement          [Push ✅] [Email ✅]│
│                                  │
│ TIME TRACKING                    │
│ Shift Reminder        [Push ✅] [SMS ✅]│
│ Timesheet Approved    [Push ✅]        │
│                                  │
│ Reminder Timing: [30 min before ▾]│
│                                  │
│ Quiet Hours: 10 PM - 7 AM ✅      │
│                                  │
└──────────────────────────────────┘
```

---

## 10. Offline Capabilities

### 10.1 Offline Strategy

| Feature | Offline Support | Sync Strategy |
|---------|----------------|---------------|
| View Schedule (current + next week) | ✅ Full | Cache on fetch; refresh on reconnect |
| Shift Details | ✅ Full | Cached with schedule |
| Task Checklist (toggle items) | ✅ Full | Queue toggles; sync on reconnect |
| Side Work Checklist | ✅ Full | Queue completions; sync on reconnect; photo uploads queued |
| View Messages (recent) | ✅ Partial (last 50 msgs per conversation) | Cache + sync delta |
| Send Messages | ✅ Queued | Queue locally; send on reconnect |
| Clock In/Out | ⚠️ Limited | Queue with GPS timestamp; sync on reconnect; flag for manager review |
| View Timesheets | ✅ Read-only | Cached |
| View Certifications | ✅ Read-only | Cached |
| Cross-Training Progress | ✅ Read-only | Cached on fetch; refresh on reconnect |
| Recognition History | ✅ Read-only | Cached on fetch; refresh on reconnect |
| Tenure & Milestones | ✅ Full | Calculated locally from cached hire_date |
| Safety Score | ✅ Read-only | Cached on fetch |
| Availability Preference | ⚠️ Queued | Queue preference changes; sync on reconnect |
| Submit Leave Request | ❌ | Requires connectivity |
| Swap Request | ❌ | Requires connectivity |
| Available Shifts | ❌ | Requires connectivity |

### 10.2 Local Database Schema

```dart
// Drift (SQLite) tables for offline cache:
// - cached_shifts (id, schedule_id, employee_id, start_at, end_at, shift_type_code, ...)
// - cached_tasks (id, title, items_json, ...)
// - cached_messages (id, conversation_id, body, sender, created_at)
// - cached_cross_training (employee_id, station_id, proficiency_level, certified_at, ...)  ← NEW
// - cached_recognition (id, employee_id, type, date, notes, ...)                           ← NEW
// - pending_actions (id, type, payload_json, created_at, synced_at)
```

### 10.3 Sync Queue

```dart
// Pending actions queue for offline operations:
class PendingAction {
  String id;
  String type;     // 'clock_in', 'clock_out', 'task_toggle', 'message_send'
  Map payload;     // Full request payload
  DateTime createdAt;
  DateTime? syncedAt;
  int retryCount;
}

// On connectivity restored:
// 1. Process pending actions in FIFO order
// 2. For each: send to API
// 3. On success: mark synced
// 4. On conflict (e.g., clock-in time dispute): flag for manual review
// 5. Refresh all caches
```

### 10.4 Offline UI Indicators

```
┌──────────────────────────────────┐
│ ⚠️ You're offline. Changes will  │
│ sync when you reconnect.         │
└──────────────────────────────────┘
```

- Grey banner at top when offline
- Pending sync badge (e.g., "2 pending")
- Stale data indicator: "Last updated 2h ago"

---

## 11. Location Services & Geofencing

### 11.1 GPS Flow for Clock In/Out

```
Employee taps "Clock In"
  ↓
Request Location Permission (if not granted)
  ↓
Get current GPS coordinates (high accuracy)
  ↓
Send to API: POST /time-entries/clock-in
  { lat, lng, shift_id }
  ↓
Backend validates against geofence:
  ├── Inside radius → Clock in confirmed ✅
  ├── Outside radius → Reject with distance info ❌
  └── No geofence configured → Always allow ✅
```

### 11.2 Location Permission Handling

```
Permission states:
  - Not determined → Request on first clock-in attempt
  - When In Use → Sufficient (don't need Always)
  - Denied → Show explanation dialog + link to Settings
  - Restricted → Inform user, allow manual entry by manager

iOS: Request "When In Use" only
Android: Request ACCESS_FINE_LOCATION (API 31+: also ACCESS_COARSE_LOCATION)
```

### 11.3 Background Geofencing (Optional, P2)

If background geofence monitoring is enabled (opt-in):

```
- Register geofence regions for assigned locations
- On entry → Show "You've arrived at work" notification with quick clock-in
- On exit → Show "Leaving work area" notification with clock-out reminder
- Battery-efficient: OS-level geofence monitoring (not continuous GPS)
```

### 11.4 GPS Privacy

- GPS coordinates sent ONLY during clock in/out
- No continuous tracking
- Coordinates stored server-side for audit
- Users informed via permission dialog
- Settings screen shows which locations have geofences

---

## 12. Platform-Specific Considerations

### 12.1 iOS

| Feature | Implementation |
|---------|---------------|
| Push Notifications | APNs via FCM bridge |
| Background Refresh | `BGAppRefreshTask` for schedule cache |
| Calendar Extension | Share Extension for .ics import |
| Location | `CLLocationManager` (When In Use) |
| Status Bar | Adaptive (light/dark based on theme) |
| Haptic Feedback | On clock in/out tap, task completion |
| Dynamic Type | Support system font size preferences |
| Minimum iOS | 15.0+ |

### 12.2 Android

| Feature | Implementation |
|---------|---------------|
| Push Notifications | FCM direct |
| Notification Channels | schedule_updates, messages, time_tracking, announcements |
| Background Work | WorkManager for pending sync |
| Location | FusedLocationProviderClient (fine) |
| Material You | Dynamic color theming (Android 12+) |
| Edge-to-Edge | Support gesture navigation |
| PiP (Picture-in-Picture) | Not needed |
| Minimum Android | API 26 (Android 8.0) |

### 12.3 Shared Behavior

| Feature | Behavior |
|---------|----------|
| Dark Mode | Support system preference + manual toggle |
| Orientation | Portrait only (except tablets: landscape supported) |
| Tablet Layout | Adaptive layout: split-pane for messages, wider schedule grid |
| Font Scaling | Respect system accessibility font sizes |
| Language | English (initially); l10n framework ready for future (intl package) |

---

## 13. State Management Architecture

### 13.1 Riverpod Provider Structure

```dart
// Auth
final authProvider = StateNotifierProvider<AuthNotifier, AuthState>(...);
final currentUserProvider = Provider<Employee>((ref) => ...);

// Schedule
final myShiftsProvider = FutureProvider.family<List<Shift>, String>((ref, week) => ...);
final shiftDetailProvider = FutureProvider.family<Shift, String>((ref, id) => ...);
final availableShiftsProvider = FutureProvider<List<Shift>>((ref) => ...);

// Time Tracking
final activeTimeEntryProvider = StreamProvider<TimeEntry?>((ref) => ...);
final myTimesheetsProvider = FutureProvider.family<Timesheet, String>((ref, period) => ...);

// Communication
final conversationsProvider = StreamProvider<List<Conversation>>((ref) => ...);
final messagesProvider = StreamProvider.family<List<Message>, String>((ref, convId) => ...);
final unreadCountProvider = StreamProvider<int>((ref) => ...);

// Tasks
final myTasksProvider = FutureProvider<List<Task>>((ref) => ...);

// Notifications
final notificationsProvider = StreamProvider<List<AppNotification>>((ref) => ...);
final notificationCountProvider = Provider<int>((ref) => ...);

// Cross-Training (NEW — FR-EXCEL-009)
final myCrossTrainingProvider = FutureProvider<List<StationProficiency>>((ref) => ...);
final stationDetailProvider = FutureProvider.family<StationProficiency, String>((ref, stationId) => ...);
final teamCrossTrainingProvider = FutureProvider<CrossTrainingMatrix>((ref) => ...);  // manager

// Recognition (NEW — FR-EXCEL-017)
final myRecognitionProvider = FutureProvider<List<RecognitionEntry>>((ref) => ...);

// Employee Profile Extensions (NEW — FR-EXCEL-006, 007, 008)
final myTenureProvider = Provider<TenureInfo>((ref) => ...);            // computed from hire_date
final mySafetyScoreProvider = FutureProvider<SafetyScore>((ref) => ...);
final myAvailabilityPrefProvider = StateNotifierProvider<AvailabilityPrefNotifier, AvailabilityPref>((ref) => ...);

// Hours Variance (NEW — FR-EXCEL-014, manager)
final hoursVarianceProvider = FutureProvider.family<List<HoursVariance>, String>((ref, week) => ...);

// Connectivity
final connectivityProvider = StreamProvider<bool>((ref) => ...);
final pendingSyncCountProvider = Provider<int>((ref) => ...);
```

### 13.2 Data Flow

```
UI Widget
  ↓ ref.watch(provider)
Provider (Riverpod)
  ↓ calls
Repository (abstracts data source)
  ├── Remote (API via Dio)
  └── Local (Drift/Hive cache)
  ↓
State emitted to UI
```

---

## 14. API Integration

### 14.1 HTTP Client (Dio)

```dart
// Configured with:
// - Base URL from environment config
// - Bearer token interceptor (auto-attach pizzasys token, handle 401 → re-login)
// - Retry interceptor (1x retry on network error)
// - Logging interceptor (debug only)
// - Connectivity-aware (queue requests when offline)
```

### 14.2 WebSocket (Pusher)

```dart
// Connect on app start (after auth):
// Subscribe to:
//   - private-user.{userId} → notifications, shift updates
//   - private-conversation.{id} → messages (per open conversation)
//   - private-org.{orgId} → announcements

// Unsubscribe on app background (conserve resources)
// Resubscribe on app foreground
```

### 14.3 Error Handling

| Error | Behavior |
|-------|----------|
| 401 Unauthorized | Redirect to login screen (token invalid/expired) |
| 403 Forbidden | Show "Permission denied" snackbar |
| 404 Not Found | Show "Not found" screen |
| 422 Validation | Show field-level errors in form |
| 429 Rate Limited | Show "Please wait" + automatic retry after delay |
| 500+ Server Error | Show "Something went wrong" + retry button |
| Network Error | Show offline banner + queue action if supported |

---

## 15. Performance & Optimization

### 15.1 Targets

| Metric | Target |
|--------|--------|
| Cold start | < 2s |
| API response render | < 500ms |
| Scroll performance | 60 FPS |
| App size (APK/IPA) | < 30MB |
| Memory usage | < 150MB typical |
| Battery (1h active use) | < 5% drain |

### 15.2 Strategies

| Strategy | Implementation |
|----------|---------------|
| Image caching | `cached_network_image` for avatars |
| List virtualization | `ListView.builder` (Flutter default lazy rendering) |
| Pagination | Infinite scroll with cursor-based pagination |
| Background fetch | Prefetch next week schedule on current week load |
| Compression | gzip on API responses |
| Minimal rebuilds | `ref.select()` in Riverpod to minimize widget rebuilds |
| Asset optimization | SVG for icons; WebP for images |
| Code splitting | Deferred imports for rarely-used features |

---

## 16. Accessibility

### 16.1 Requirements

| Requirement | Implementation |
|-------------|---------------|
| VoiceOver (iOS) / TalkBack (Android) | All widgets have semantic labels |
| Large text | Respect system font scale; layouts adapt |
| Color contrast | 4.5:1 minimum; test with color blindness simulators |
| Touch targets | Minimum 48x48dp for all interactive elements |
| Clock button | 72x72dp minimum (critical action) |
| Screen reader for schedule | "Monday March 23, Server shift, 9 AM to 5 PM at Downtown" |
| Haptic feedback | Confirm clock in/out, task completion |
| Reduce animations | Respect `MediaQuery.of(context).disableAnimations` |

---

## 17. Traceability Matrix

| Screen / Feature | SRS Requirements | Backend Endpoints |
|-----------------|-----------------|-------------------|
| My Schedule | FR-MOB-001, FR-SCHED-001 | GET /my/shifts |
| Shift Detail | FR-MOB-001, FR-SCHED-001 | GET /shifts/{id} |
| My Station/Section | FR-MOB-001, FR-REST-001 | GET /my/station-assignment |
| Available Shifts | FR-MOB-003, FR-SCHED-006 | GET /available-shifts, POST .../apply |
| Shift Swap | FR-MOB-004, FR-SCHED-009 | POST /shift-swaps, POST .../respond |
| Unavailability | FR-SCHED-010 | GET/POST /unavailability |
| Time-Off Request | FR-MOB-003, FR-PTO-001 | POST /leave-requests |
| Clock In/Out | FR-MOB-002, FR-TIME-001 | POST /time-entries/clock-in, clock-out |
| Kiosk Mode | FR-MOB-002, FR-TIME-002 | POST /time-entries/kiosk/clock-in |
| Break Management | FR-MOB-002, FR-BREAK-001 | POST /time-entries/{id}/break/start, end |
| Geofencing | FR-MOB-009, FR-TIME-008 | Validated server-side on clock-in |
| Side Work Checklist | FR-MOB-007, FR-REST-002 | GET /my/sidework, POST .../complete |
| My Timesheets | FR-TIME-003 | GET /my/timesheets |
| Certification Wallet | FR-REST-003, FR-DOC-001 | GET /my/certifications, POST .../upload |
| Training Progress | FR-REST-004 | GET /my/training-progress |
| Tip Pool Summary | FR-REST-005 | GET /my/tip-pool-info |
| Messaging | FR-MOB-005, FR-COMM-001 | GET/POST /conversations, /messages |
| Newsfeed | FR-COMM-003 | GET /newsfeed-pages, /posts |
| Announcements | FR-COMM-004 | GET /announcements |
| Tasks | FR-MOB-007, FR-TASK-002 | GET /my/tasks, POST .../toggle |
| Documents | FR-DOC-001 | GET /employees/{id}/documents |
| Push Notifications | FR-MOB-006 | POST /devices, GET /notifications |
| Notification Preferences | FR-MOB-006 | GET/PATCH /notification-preferences |
| Offline Schedule | FR-MOB-008 | Cached locally |
| GPS Clock-in | FR-MOB-009, FR-TIME-008 | POST /time-entries/clock-in (with lat/lng) |
| Dark Mode | FR-MOB-011 | N/A (client-side) |
| Calendar Sync | FR-MOB-012, FR-SCHED-012 | GET /calendar/feed |
| My Cross-Training | FR-EXCEL-009 | GET /my/cross-training |
| Station Training Detail | FR-EXCEL-009 | GET /my/cross-training/{stationId} |
| My Recognition | FR-EXCEL-017 | GET /my/recognition |
| Tenure & Milestones | FR-EXCEL-008 | GET /my/tenure (computed from /my/profile) |
| Safety Score | FR-EXCEL-007 | GET /my/safety-score |
| Uniform Tracking | FR-EXCEL-006 | GET /my/uniform-status |
| Availability Preference | FR-EXCEL-005 | GET/PATCH /my/availability-preference |
| Schedule Print/Share | FR-EXCEL-019, FR-EXCEL-001 | GET /my/schedule/export |
| Shift Type Badge | FR-EXCEL-001 | Included in GET /my/shifts response |
| Configurable Week Start | FR-EXCEL-015 | GET /organizations/{id}/settings |
| Manager: Cross-Training Matrix | FR-EXCEL-009 | GET /cross-training-matrix |
| Manager: Issue Recognition | FR-EXCEL-017 | POST /employees/{id}/recognition |
| Manager: Hours Variance | FR-EXCEL-014 | GET /reports/hours-variance |


---

*End of Mobile Scope Document*  
*Version 1.2 — March 23, 2026*
