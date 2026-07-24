# Manual Test Plan

## Overview
This document provides comprehensive manual testing procedures for the Agents Builder platform. Each section covers a specific page or feature with test cases, expected results, and acceptance criteria.

**Testing Guidelines:**
- Perform tests in order (basic → advanced)
- Document any deviations from expected behavior
- Include browser and version in test notes
- Test on desktop (Chrome, Firefox, Safari) and mobile (iOS Safari, Android Chrome)
- Test with both valid and invalid inputs

---

## 1. Authentication & Sign In

### Test Case 1.1: Valid Sign In
**Steps:**
1. Navigate to `/auth/signin`
2. Enter valid email and password
3. Click "Sign In" button

**Expected Results:**
- Redirect to `/dashboard`
- User authentication token is stored
- User profile is accessible

**Acceptance Criteria:**
- ✅ Sign in completes within 3 seconds
- ✅ No error messages displayed
- ✅ User is fully authenticated

---

### Test Case 1.2: Invalid Credentials
**Steps:**
1. Navigate to `/auth/signin`
2. Enter invalid email or password
3. Click "Sign In" button

**Expected Results:**
- Error message displayed
- User stays on sign-in page
- No redirection occurs

**Acceptance Criteria:**
- ✅ Clear error message shown
- ✅ Fields are not cleared (convenience)
- ✅ Can retry immediately

---

### Test Case 1.3: Empty Fields
**Steps:**
1. Navigate to `/auth/signin`
2. Leave email and/or password empty
3. Click "Sign In" button

**Expected Results:**
- Validation error displayed
- Field is highlighted

**Acceptance Criteria:**
- ✅ Inline validation appears
- ✅ Button disabled or shows error

---

### Test Case 1.4: Sign Out
**Steps:**
1. Sign in to the application
2. Click sign out button (usually in top-right or profile menu)
3. Confirm sign out if prompted

**Expected Results:**
- User is logged out
- Redirect to sign-in page
- Session tokens are cleared

**Acceptance Criteria:**
- ✅ No protected content accessible
- ✅ Must re-authenticate to access dashboard

---

## 2. Dashboard Page

### Test Case 2.1: Dashboard Load
**Steps:**
1. Navigate to `/dashboard`
2. Wait for page to fully load

**Expected Results:**
- Dashboard displays without errors
- Stats cards show data (or skeletons)
- Quick actions are visible
- No console errors

**Acceptance Criteria:**
- ✅ Page loads within 2 seconds
- ✅ All UI elements render correctly
- ✅ Responsive layout

---

### Test Case 2.2: Stats Cards
**Steps:**
1. Navigate to `/dashboard`
2. Examine stats cards (Total Agents, Conversations, Documents, API Calls)
3. Hover over each stat card

**Expected Results:**
- Stats display with correct values
- Hover effects work smoothly
- Icons are visible and aligned

**Acceptance Criteria:**
- ✅ All 4 stat cards display
- ✅ Hover interaction is smooth
- ✅ Values are formatted correctly

---

### Test Case 2.3: Quick Actions
**Steps:**
1. Navigate to `/dashboard`
2. Click each quick action card:
   - Create Agent
   - Upload Documents
   - Create Workflow
   - Manage Variables

**Expected Results:**
- Each action navigates to correct page
- Pages load successfully

**Acceptance Criteria:**
- ✅ All 4 actions work
- ✅ No 404 errors
- ✅ Correct destinations

---

### Test Case 2.4: Recent Activity
**Steps:**
1. Navigate to `/dashboard`
2. Check Recent Activity section

**Expected Results:**
- Activities are listed (if any)
- Empty state shows when no activities
- Activities have timestamps and icons

**Acceptance Criteria:**
- ✅ Activities display correctly
- ✅ Empty state is friendly
- ✅ No console errors

---

## 3. Agents Page

### Test Case 3.1: Agents List Load
**Steps:**
1. Navigate to `/dashboard/agents`
2. Wait for page to load
3. Verify agents are listed

**Expected Results:**
- Agent cards display
- Loading states transition smoothly
- Error handling if no agents exist

**Acceptance Criteria:**
- ✅ Page loads within 2 seconds
- ✅ Agents display with correct info
- ✅ Loading skeleton shown during fetch

---

### Test Case 3.2: Search Agents
**Steps:**
1. Navigate to `/dashboard/agents`
2. Enter search term in search input
3. Observe filtered results

**Expected Results:**
- Agents list filters in real-time
- Case-insensitive search works
- Partial matches included

**Acceptance Criteria:**
- ✅ Search is responsive
- ✅ Results update instantly
- ✅ Empty state for no matches

---

### Test Case 3.3: Create Agent
**Steps:**
1. Navigate to `/dashboard/agents/new`
2. Fill required fields:
   - Name
   - Type (single/workflow)
   - System prompt template
   - Model configuration
3. Click "Create Agent"

**Expected Results:**
- Agent is created
- Redirect to agents list
- New agent appears in list

**Acceptance Criteria:**
- ✅ Form validates correctly
- ✅ Creation succeeds
- ✅ Redirect happens automatically

---

### Test Case 3.4: Edit Agent
**Steps:**
1. Navigate to `/dashboard/agents`
2. Click edit button on an agent
3. Modify agent details
4. Save changes

**Expected Results:**
- Agent details update
- Changes reflected in list
- No data loss

**Acceptance Criteria:**
- ✅ Pre-populated form
- ✅ Save succeeds
- ✅ Updates visible immediately

---

### Test Case 3.5: Delete Agent
**Steps:**
1. Navigate to `/dashboard/agents`
2. Click delete button on an agent
3. Confirm deletion in dialog

**Expected Results:**
- Agent is removed
- Confirmation message appears
- List updates

**Acceptance Criteria:**
- ✅ Confirmation dialog appears
- ✅ Deletion completes
- ✅ Agent removed from UI

---

## 4. Agent Detail / Edit Page

### Test Case 4.1: Load Agent Details
**Steps:**
1. Navigate to `/dashboard/agents/[id]`
2. Wait for page to load

**Expected Results:**
- Agent details display
- Configuration is editable
- All sections load

**Acceptance Criteria:**
- ✅ Page loads correctly
- ✅ All data present
- ✅ No console errors

---

### Test Case 4.2: Agent Configuration
**Steps:**
1. Open an agent for editing
2. Test each configuration section:
   - Basic info (name, description)
   - Model config (provider, model, temperature)
   - Tools configuration
   - Memory settings
   - RAG settings
3. Save changes

**Expected Results:**
- Each section works correctly
- Validation occurs per field
- Save updates all changes

**Acceptance Criteria:**
- ✅ All sections functional
- ✅ Validation feedback clear
- ✅ Save persists all changes

---

### Test Case 4.3: Tool Configuration
**Steps:**
1. Edit an agent
2. Add a new tool
3. Configure tool settings
4. Save agent

**Expected Results:**
- Tool is added
- Configuration is saved
- Tool appears in agent config

**Acceptance Criteria:**
- ✅ Tool addition works
- ✅ Settings save correctly
- ✅ Validation prevents invalid configs

---

## 5. Chat Interface

### Test Case 5.1: Send Message
**Steps:**
1. Navigate to `/dashboard/chat`
2. Select an agent
3. Type a message
4. Send message

**Expected Results:**
- Message appears in chat
- AI responds (eventually)
- Messages are timestamped

**Acceptance Criteria:**
- ✅ Message sends successfully
- ✅ Response received
- ✅ No console errors

---

### Test Case 5.2: Multi-turn Conversation
**Steps:**
1. Start a conversation
2. Send multiple messages in sequence
3. Verify context is maintained

**Expected Results:**
- All messages display
- AI maintains conversation context
- No duplicate messages

**Acceptance Criteria:**
- ✅ Conversation flows naturally
- ✅ Context preserved
- ✅ Messages in correct order

---

### Test Case 5.3: Switch Agents
**Steps:**
1. Start conversation with Agent A
2. Switch to Agent B
3. Send message to Agent B

**Expected Results:**
- New conversation starts
- Agent A conversation preserved
- No cross-contamination

**Acceptance Criteria:**
- ✅ Clean agent switch
- ✅ Independent conversations
- ✅ UI updates correctly

---

## 6. Documents Page

### Test Case 6.1: Upload Document
**Steps:**
1. Navigate to `/dashboard/documents`
2. Click upload button
3. Select a file (PDF, TXT, DOCX)
4. Wait for upload to complete

**Expected Results:**
- File uploads successfully
- Document appears in list
- Progress indicator shows

**Acceptance Criteria:**
- ✅ Upload completes
- ✅ Document visible
- ✅ No errors in console

---

### Test Case 6.2: Document List Display
**Steps:**
1. Navigate to `/dashboard/documents`
2. Verify documents display correctly
3. Check document metadata

**Expected Results:**
- Documents listed with icons
- Metadata visible (name, size, date)
- Documents are selectable

**Acceptance Criteria:**
- ✅ All documents display
- ✅ Icons match file types
- ✅ Metadata accurate

---

### Test Case 6.3: Delete Document
**Steps:**
1. Navigate to `/dashboard/documents`
2. Select a document
3. Click delete
4. Confirm deletion

**Expected Results:**
- Document removed
- Confirmation shown
- List updates

**Acceptance Criteria:**
- ✅ Deletion confirmed
- ✅ Document gone
- ✅ UI updates immediately

---

### Test Case 6.4: Document Search
**Steps:**
1. Navigate to `/dashboard/documents`
2. Enter search term
3. Observe filtered results

**Expected Results:**
- Documents filter by name
- Case-insensitive search
- Partial matches included

**Acceptance Criteria:**
- ✅ Search works correctly
- ✅ Real-time filtering
- ✅ Empty state for no results

---

## 7. Workflows Page

### Test Case 7.1: Workflows List
**Steps:**
1. Navigate to `/dashboard/workflows`
2. Verify workflows display

**Expected Results:**
- Workflow cards show
- Details visible (name, description)
- Actions available (edit, delete)

**Acceptance Criteria:**
- ✅ All workflows displayed
- ✅ Details accurate
- ✅ Actions functional

---

### Test Case 7.2: Create Workflow
**Steps:**
1. Navigate to `/dashboard/workflows`
2. Click "Create Workflow"
3. Enter name and description
4. Click save

**Expected Results:**
- Workflow created
- Redirect to workflow builder
- New workflow ID assigned

**Acceptance Criteria:**
- ✅ Creation succeeds
- ✅ Redirect happens
- ✅ Builder loads with new workflow

---

### Test Case 7.3: Workflow Cards
**Steps:**
1. Navigate to `/dashboard/workflows`
2. Hover over workflow cards
3. Check card details

**Expected Results:**
- Hover effects work
- Card shows metadata
- Quick actions visible

**Acceptance Criteria:**
- ✅ Hover smooth
- ✅ Details complete
- ✅ Actions accessible

---

## 8. Workflow Builder (Custom Canvas)

### Test Case 8.1: Canvas Load
**Steps:**
1. Navigate to `/dashboard/workflows/builder?id=[existing-workflow-id]`
2. Wait for canvas to load
3. Verify workflow renders

**Expected Results:**
- Canvas displays workflow
- Nodes positioned correctly
- Edges connect properly

**Acceptance Criteria:**
- ✅ Canvas loads
- ✅ Workflow renders
- ✅ No errors

---

### Test Case 8.2: Add Node from Palette
**Steps:**
1. Open workflow builder
2. Open node palette
3. Drag a node to canvas
4. Release mouse

**Expected Results:**
- Node appears on canvas
- Node has correct type
- Node is selectable

**Acceptance Criteria:**
- ✅ Drag works smoothly
- ✅ Node positioned at drop
- ✅ Node shows in state

---

### Test Case 8.3: Connect Nodes
**Steps:**
1. Add two nodes to canvas
2. Drag from output port of first node
3. Drop on input port of second node

**Expected Results:**
- Edge created between nodes
- Edge connects correct ports
- Edge is visible

**Acceptance Criteria:**
- ✅ Connection succeeds
- ✅ Edge displays correctly
- ✅ Edge saved to state

---

### Test Case 8.4: Move Nodes
**Steps:**
1. Add node to canvas
2. Drag node to new position
3. Release mouse

**Expected Results:**
- Node moves smoothly
- Node stays at new position
- Edges follow node

**Acceptance Criteria:**
- ✅ Drag is responsive
- ✅ Position updates
- ✅ Edges re-render

---

### Test Case 8.5: Delete Node
**Steps:**
1. Add node to canvas
2. Select node
3. Click delete button

**Expected Results:**
- Node removed
- Related edges removed
- Canvas updates

**Acceptance Criteria:**
- ✅ Deletion confirmed
- ✅ Edges cleaned up
- ✅ UI updates

---

### Test Case 8.6: Canvas Zoom
**Steps:**
1. Add nodes to canvas
2. Use zoom controls (+/- buttons or scroll wheel)
3. Observe canvas zoom

**Expected Results:**
- Canvas zooms in/out
- Nodes scale properly
- Edges remain connected

**Acceptance Criteria:**
- ✅ Zoom smooth
- ✅ No visual artifacts
- ✅ Connections maintained

---

### Test Case 8.7: Canvas Pan
**Steps:**
1. Add nodes to canvas
2. Click and drag on empty canvas area
3. Pan around

**Expected Results:**
- Canvas pans smoothly
- Nodes move together
- No edge issues

**Acceptance Criteria:**
- ✅ Pan responsive
- ✅ Nodes stay relative
- ✅ No jitters

---

### Test Case 8.8: Node Selection
**Steps:**
1. Add multiple nodes
2. Click a node to select
3. Observe selection state

**Expected Results:**
- Node highlights when selected
- Config panel opens
- Previous selection clears

**Acceptance Criteria:**
- ✅ Selection visible
- ✅ Panel updates
- ✅ Single selection works

---

### Test Case 8.9: Node Configuration
**Steps:**
1. Select a node
2. Modify node configuration in config panel
3. Save changes

**Expected Results:**
- Configuration updates
- Node data reflects changes
- No validation errors

**Acceptance Criteria:**
- ✅ Form works correctly
- ✅ Changes persist
- ✅ Validation feedback

---

### Test Case 8.10: Delete Edge
**Steps:**
1. Create edge between nodes
2. Click edge to select
3. Delete edge

**Expected Results:**
- Edge removed
- Nodes remain
- No connections

**Acceptance Criteria:**
- ✅ Edge selected
- ✅ Deletion succeeds
- ✅ UI updates

---

### Test Case 8.11: Workflow Validation
**Steps:**
1. Create workflow with nodes and edges
2. Click "Validate" button
3. Check validation results

**Expected Results:**
- Validation runs
- Errors/warnings displayed
- Status shown (valid/invalid)

**Acceptance Criteria:**
- ✅ Validation completes
- ✅ Feedback clear
- ✅ Errors accurate

---

### Test Case 8.12: Save Workflow
**Steps:**
1. Create or modify workflow
2. Click "Save" or "Save As..."
3. Enter workflow details
4. Confirm save

**Expected Results:**
- Workflow saves successfully
- Success message appears
- Redirect to builder with saved workflow

**Acceptance Criteria:**
- ✅ Save succeeds
- ✅ Data persists
- ✅ Redirect correct

---

### Test Case 8.13: Export Workflow
**Steps:**
1. Create workflow
2. Click "Export" button
3. Verify file download

**Expected Results:**
- JSON file downloads
- File contains workflow data
- File is readable

**Acceptance Criteria:**
- ✅ Download triggers
- ✅ File valid JSON
- ✅ Data complete

---

### Test Case 8.14: Import Workflow
**Steps:**
1. Click "Import" button
2. Select workflow JSON file
3. Confirm import

**Expected Results:**
- Workflow loads
- Nodes and edges display
- Can continue editing

**Acceptance Criteria:**
- ✅ Import succeeds
- ✅ Canvas populates
- ✅ No errors

---

## 9. Node Testing Panel (NEW)

### Test Case 9.1: Test Panel Load
**Steps:**
1. Open workflow builder
2. Select a node
3. Click "Test" button in toolbar

**Expected Results:**
- Test panel opens
- Node info displays
- Input field is ready

**Acceptance Criteria:**
- ✅ Panel opens smoothly
- ✅ Node data loads
- ✅ No console errors

---

### Test Case 9.2: Mock Node Execution
**Steps:**
1. Open test panel for a node
2. Enter input JSON data
3. Click "Test Node"
4. Wait for execution

**Expected Results:**
- Execution runs
- Output appears
- Logs show progress
- Duration displayed

**Acceptance Criteria:**
- ✅ Execution completes
- ✅ Output displays
- ✅ Logs detailed
- ✅ Duration accurate

---

### Test Case 9.3: Execution Logs
**Steps:**
1. Execute node in test panel
2. Observe execution logs
3. Expand/collapse log entries

**Expected Results:**
- Logs appear in order
- Each log has timestamp
- Logs expand to show details
- Color-coded by level

**Acceptance Criteria:**
- ✅ Logs readable
- ✅ Expansion works
- ✅ Colors appropriate

---

### Test Case 9.4: Download Logs
**Steps:**
1. Execute node in test panel
2. Click download logs button
3. Verify JSON download

**Expected Results:**
- JSON file downloads
- File contains all logs
- File includes metadata

**Acceptance Criteria:**
- ✅ Download triggers
- ✅ JSON valid
- ✅ Data complete

---

### Test Case 9.5: Deactivate Node
**Steps:**
1. Select node in test panel
2. Toggle "Deactivate" switch
3. Observe state change

**Expected Results:**
- Node marked deactivated
- Execution blocked
- Visual indicator shows

**Acceptance Criteria:**
- ✅ Toggle works
- ✅ Status updates
- ✅ Execute disabled

---

### Test Case 9.6: Node Settings
**Steps:**
1. Open test panel
2. Expand "Advanced Settings"
3. Toggle settings:
   - Execute Once
   - Retry On Fail
   - Always Output Data

**Expected Results:**
- Settings toggle
- Logs record changes
- Settings persist

**Acceptance Criteria:**
- ✅ All settings work
- ✅ Log entries added
- ✅ No errors

---

### Test Case 9.7: Max Retries
**Steps:**
1. Enable "Retry On Fail"
2. Set max retries
3. Execute node

**Expected Results:**
- Retry limit respected
- Logs show attempts
- Stopping after max

**Acceptance Criteria:**
- ✅ Retry limit works
- ✅ Logs track attempts
- ✅ Stops correctly

---

### Test Case 9.8: Clear Data
**Steps:**
1. Execute node with data
2. Click "Clear Data" from context menu
3. Verify cleared

**Expected Results:**
- Input data cleared
- Output data cleared
- Logs remain

**Acceptance Criteria:**
- ✅ Clears inputs/outputs
- ✅ Preserves logs
- ✅ UI updates

---

### Test Case 9.9: Context Menu Actions
**Steps:**
1. Open test panel
2. Click context menu (three dots)
3. Test each action:
   - Execute
   - Deactivate/Activate
   - Duplicate
   - Clear Data
   - Reset Settings
   - Delete

**Expected Results:**
- All actions work
- Each performs correctly
- No unexpected behavior

**Acceptance Criteria:**
- ✅ Menu opens
- ✅ All items work
- ✅ Confirmation for delete

---

### Test Case 9.10: Different Node Types
**Steps:**
1. Test each node type:
   - start_trigger
   - webhook_trigger
   - agent_action
   - script_execution
   - content_generator
   - social_publisher
   - media_analyzer
   - workflow_orchestrator
2. Observe different mock outputs

**Expected Results:**
- Each type executes
- Outputs match type
- No errors

**Acceptance Criteria:**
- ✅ All types work
- ✅ Outputs appropriate
- ✅ No crashes

---

## 10. Variables Page

### Test Case 10.1: Variables List
**Steps:**
1. Navigate to `/dashboard/variables`
2. Verify variables display

**Expected Results:**
- Variables listed
- Types visible
- Values shown

**Acceptance Criteria:**
- ✅ List loads
- ✅ All variables show
- ✅ No errors

---

### Test Case 10.2: Create Variable
**Steps:**
1. Navigate to `/dashboard/variables`
2. Click "Create Variable"
3. Fill variable details
4. Save

**Expected Results:**
- Variable created
- Appears in list
- Details correct

**Acceptance Criteria:**
- ✅ Creation succeeds
- ✅ Validation works
- ✅ List updates

---

### Test Case 10.3: Edit Variable
**Steps:**
1. Navigate to `/dashboard/variables`
2. Click edit on variable
3. Modify value
4. Save

**Expected Results:**
- Variable updates
- Changes reflected
- No data loss

**Acceptance Criteria:**
- ✅ Edit works
- ✅ Changes persist
- ✅ UI updates

---

### Test Case 10.4: Delete Variable
**Steps:**
1. Navigate to `/dashboard/variables`
2. Select variable
3. Delete
4. Confirm

**Expected Results:**
- Variable removed
- List updates
- Confirmation shown

**Acceptance Criteria:**
- ✅ Deletion works
- ✅ UI updates
- ✅ Confirmation shown

---

## 11. Settings Page

### Test Case 11.1: Settings Load
**Steps:**
1. Navigate to `/dashboard/settings`
2. Wait for page to load

**Expected Results:**
- Settings display
- Current values shown
- All sections accessible

**Acceptance Criteria:**
- ✅ Page loads
- ✅ Values correct
- ✅ No errors

---

### Test Case 11.2: Update Profile
**Steps:**
1. Navigate to `/dashboard/settings`
2. Modify profile fields
3. Save changes

**Expected Results:**
- Profile updates
- Changes reflected
- Success message

**Acceptance Criteria:**
- ✅ Form works
- ✅ Save succeeds
- ✅ UI updates

---

### Test Case 11.3: API Key Management
**Steps:**
1. Navigate to API Keys section
2. Generate new API key
3. Test key usage
4. Delete key

**Expected Results:**
- Key generates
- Key works
- Key deleted

**Acceptance Criteria:**
- ✅ Generation works
- ✅ Key functional
- ✅ Deletion works

---

## 12. MCP Page

### Test Case 12.1: MCP Server List
**Steps:**
1. Navigate to `/dashboard/mcp`
2. Verify servers display

**Expected Results:**
- MCP servers listed
- Status indicators shown
- Tool counts visible

**Acceptance Criteria:**
- ✅ List loads
- ✅ Status accurate
- ✅ Details complete

---

### Test Case 12.2: Connect MCP Server
**Steps:**
1. Click "Connect MCP Server"
2. Enter server URL
3. Configure credentials
4. Connect

**Expected Results:**
- Connection succeeds
- Server appears in list
- Tools available

**Acceptance Criteria:**
- ✅ Connection works
- ✅ Server added
- ✅ Tools listed

---

## 13. Monitoring Page

### Test Case 13.1: Monitoring Dashboard
**Steps:**
1. Navigate to `/dashboard/monitoring`
2. Observe dashboard metrics

**Expected Results:**
- Metrics display
- Charts render
- Data updates

**Acceptance Criteria:**
- ✅ Dashboard loads
- ✅ Metrics accurate
- ✅ Charts functional

---

## Cross-Page Tests

### Test Case CP.1: Navigation
**Steps:**
1. Navigate between all major pages
2. Check breadcrumbs
3. Verify back navigation

**Expected Results:**
- Navigation smooth
- Breadcrumbs accurate
- Back buttons work

**Acceptance Criteria:**
- ✅ All pages reachable
- ✅ Breadcrumbs work
- ✅ No 404s

---

### Test Case CP.2: Responsive Design
**Steps:**
1. Resize browser to mobile size
2. Test all pages
3. Verify mobile navigation

**Expected Results:**
- Pages adapt
- Mobile menu works
- No layout breaks

**Acceptance Criteria:**
- ✅ Mobile functional
- ✅ Touch targets work
- ✅ No horizontal scroll

---

### Test Case CP.3: Error Handling
**Steps:**
1. Simulate network errors (disconnect, timeout)
2. Try actions on various pages
3. Observe error messages

**Expected Results:**
- Friendly error messages
- Recovery suggestions
- No app crashes

**Acceptance Criteria:**
- ✅ Errors handled
- ✅ Messages clear
- ✅ Recovery possible

---

## Test Execution Tracking

| Test Case | Status | Tester | Date | Notes |
|-----------|--------|---------|------|-------|
| | | | | |
| | | | | |
| | | | | |

---

## Bug Report Template

**Bug Title:**
**Test Case ID:** [e.g., 3.2]
**Severity:** [Critical/High/Medium/Low]
**Steps to Reproduce:**
1.
2.
3.
**Expected Behavior:**
**Actual Behavior:**
**Environment:** [Browser, OS]
**Screenshots/Videos:** [Attach]

---

## Test Summary Report

**Date:** [Date]
**Tester:** [Name]
**Total Test Cases:** [Number]
**Passed:** [Number]
**Failed:** [Number]
**Blocked:** [Number]
**Pass Rate:** [Percentage]

**Critical Issues:** [List]
**High Priority Issues:** [List]

**Recommendations:** [Your findings]
