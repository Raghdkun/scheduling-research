# Mobile Scope Document
# Employee Scheduling System — Flutter App (iOS & Android)

**Version:** 1.0  
**Date:** March 23, 2026  
**SRS Reference:** docs/srs/scheduling-srs.md  
**Backend Scope Reference:** docs/scope/backend-scope.md  
**Plan ID:** sched-2026-001  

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

The Flutter mobile app serves as the **primary interface for employees** and a **lightweight management tool for managers**. It focuses on:

- Viewing personal schedules
- Clock in/out (with GPS/geofencing)
- Shift swaps and availability management
- Messaging and communication
- Task completion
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
| Employee | View schedule, clock in/out, swap shifts, message, complete tasks |
| Manager | View team schedule, approve swaps, approve timesheets, post announcements, time clock kiosk mode |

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
| Biometrics | local_auth | — |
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
├── /login                    # Deep link to Central Auth (WebView/browser)
├── /login/callback           # OAuth callback handler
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
├── /documents                # My documents
├── /documents/{id}           # Document viewer
├── /notifications            # All notifications
├── /notifications/settings   # Notification preferences
├── /settings                 # App settings (theme, language)
├── /calendar-sync            # Calendar sync settings
└── /about                    # App info, version

Manager Screens (if role = manager/admin)
├── /manager/schedule         # Team schedule view
├── /manager/schedule/shift/create  # Create shift for team
├── /manager/approvals        # Pending approvals hub
│   ├── /swaps                # Swap approvals
│   ├── /time-off             # Time-off approvals
│   └── /timesheets           # Timesheet approvals
├── /manager/attendance       # Who's working now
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
  ├── Check stored JWT → Valid? → Home Screen
  ├── Check stored JWT → Expired? → Attempt silent refresh via Central Auth
  │     ├── Refresh succeeded → Home Screen
  │     └── Refresh failed → Login Screen
  └── No stored JWT → Login Screen

Login Screen
  └── "Sign In" button → Open Central Auth (WebView or system browser)
       └── OAuth2 PKCE flow → callback with auth code
            └── Exchange code for JWT → Store securely → Home Screen
```

### 4.2 Token Storage

```
iOS:  Keychain (via flutter_secure_storage)
Android: EncryptedSharedPreferences (via flutter_secure_storage)

Stored:
  - access_token (JWT)
  - refresh_token
  - token_expiry
  - user_id
  - org_id
```

### 4.3 Kiosk Mode Authentication

For shared devices (break room tablet):

```
1. Manager enables Kiosk Mode (authenticates with manager credentials)
2. App locks into Clock In/Out screen
3. Individual employees authenticate via:
   a. 4-6 digit PIN (stored as hash)
   b. Biometric (Face ID / fingerprint) if personal device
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
│ │ 🟦 Server @ Downtown       │   │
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
│ │ 🟦 Server @ Downtown       │   │
│ │ 10:00 AM - 6:00 PM (8h)   │   │
│ └────────────────────────────┘   │
│                                  │
│ This Week: 32h  |  Next: Today   │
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

### 5.2 Shift Detail Screen

```
┌──────────────────────────────────┐
│ ← Shift Details                  │
├──────────────────────────────────┤
│                                  │
│ 🟦 Server                        │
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
│  Or use biometrics: [👆 Touch]   │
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
│ Pay Period: Mar 17-30 ◄ ►        │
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
│ Total: 36h   | Est Pay: $540    │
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
│ │ today due to weather.      │   │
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
| View Messages (recent) | ✅ Partial (last 50 msgs per conversation) | Cache + sync delta |
| Send Messages | ✅ Queued | Queue locally; send on reconnect |
| Clock In/Out | ⚠️ Limited | Queue with GPS timestamp; sync on reconnect; flag for manager review |
| View Timesheets | ✅ Read-only | Cached |
| Submit Leave Request | ❌ | Requires connectivity |
| Swap Request | ❌ | Requires connectivity |
| Available Shifts | ❌ | Requires connectivity |

### 10.2 Local Database Schema

```dart
// Drift (SQLite) tables for offline cache:
// - cached_shifts (id, schedule_id, employee_id, start_at, end_at, ...)
// - cached_tasks (id, title, items_json, ...)
// - cached_messages (id, conversation_id, body, sender, created_at)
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
| Biometrics | Face ID / Touch ID via `local_auth` |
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
| Biometrics | Fingerprint / Face via BiometricPrompt |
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
// - JWT interceptor (auto-attach token, handle 401 → refresh)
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
| 401 Unauthorized | Attempt token refresh; if fails → logout |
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
| Available Shifts | FR-MOB-003, FR-SCHED-006 | GET /available-shifts, POST .../apply |
| Shift Swap | FR-MOB-004, FR-SCHED-009 | POST /shift-swaps, POST .../respond |
| Unavailability | FR-SCHED-010 | GET/POST /unavailability |
| Time-Off Request | FR-MOB-003, FR-PTO-001 | POST /leave-requests |
| Clock In/Out | FR-MOB-002, FR-TIME-001 | POST /time-entries/clock-in, clock-out |
| Kiosk Mode | FR-MOB-002, FR-TIME-002 | POST /time-entries/kiosk/clock-in |
| Break Management | FR-MOB-002, FR-BREAK-001 | POST /time-entries/{id}/break/start, end |
| Geofencing | FR-MOB-009, FR-TIME-008 | Validated server-side on clock-in |
| My Timesheets | FR-TIME-003 | GET /my/timesheets |
| Messaging | FR-MOB-005, FR-COMM-001 | GET/POST /conversations, /messages |
| Newsfeed | FR-COMM-003 | GET /newsfeed-pages, /posts |
| Announcements | FR-COMM-004 | GET /announcements |
| Tasks | FR-MOB-007, FR-TASK-002 | GET /my/tasks, POST .../toggle |
| Documents | FR-DOC-001 | GET /employees/{id}/documents |
| Push Notifications | FR-MOB-006 | POST /devices, GET /notifications |
| Notification Preferences | FR-MOB-006 | GET/PATCH /notification-preferences |
| Offline Schedule | FR-MOB-008 | Cached locally |
| GPS Clock-in | FR-MOB-009, FR-TIME-008 | POST /time-entries/clock-in (with lat/lng) |
| Biometric Auth | FR-MOB-010 | Local only (device biometrics) |
| Dark Mode | FR-MOB-011 | N/A (client-side) |
| Calendar Sync | FR-MOB-012, FR-SCHED-012 | GET /calendar/feed |

---

*End of Mobile Scope Document*  
*Version 1.0 — March 23, 2026*
