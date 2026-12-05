# Cited KB articles for the blind-scoring sheet

Full text of every knowledge-base article named in `judge-overlap-baseline-r1.md` (gold or output), so each answer can be checked against its sources without opening anything else. All content is synthetic.

## Which articles each item cites

- **4.** [KB-0023](#kb-0023), [KB-0111](#kb-0111)
- **5.** [KB-0029](#kb-0029), [KB-0032](#kb-0032), [KB-0074](#kb-0074), [KB-0076](#kb-0076), [KB-0078](#kb-0078)
- **6.** [KB-0058](#kb-0058), [KB-0112](#kb-0112)
- **7.** [KB-0063](#kb-0063), [KB-0107](#kb-0107), [KB-0114](#kb-0114)
- **8.** [KB-0066](#kb-0066)
- **9.** [KB-0075](#kb-0075), [KB-0085](#kb-0085), [KB-0109](#kb-0109)
- **10.** [KB-0126](#kb-0126)
- **11.** [KB-0002](#kb-0002), [KB-0073](#kb-0073), [KB-0076](#kb-0076)
- **12.** [KB-0003](#kb-0003), [KB-0073](#kb-0073), [KB-0134](#kb-0134)
- **13.** [KB-0078](#kb-0078)
- **14.** [KB-0073](#kb-0073)
- **15.** [KB-0013](#kb-0013), [KB-0109](#kb-0109), [KB-0112](#kb-0112), [KB-0146](#kb-0146)
- **16.** [KB-0039](#kb-0039), [KB-0073](#kb-0073)
- **17.** [KB-0080](#kb-0080)
- **19.** [KB-0115](#kb-0115)
- **22.** [KB-0112](#kb-0112)
- **23.** [KB-0073](#kb-0073)
- **29.** [KB-0042](#kb-0042), [KB-0092](#kb-0092)
- **30.** [KB-0075](#kb-0075)

---

## KB-0002

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Troubleshooting Halcyon SSO (single sign-on)

**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-10-16

#### Common Causes of Login Failure

Halcyon SSO protects employee accounts with multi-factor authentication (MFA) and account lockout policies. If you are unable to sign in, the issue typically falls into one of three categories: expired sessions, locked accounts, or MFA enrollment problems.

##### 1. Session Expiration
The Halcyon portal automatically logs out users after 20 minutes of inactivity. If you see the "Sign in with Halcyon credentials" screen, close the tab and reopen the portal URL from your bookmarks or the intranet homepage.

##### 2. Account Lockout
The system enforces a strict lockout policy to prevent unauthorized access.
*   **Policy:** Five failed password or MFA attempts within a 15-minute window will lock the account for 30 minutes.
*   **Self-Service Unlock:** After the lockout period expires, employees can unlock their own account at the portal by selecting **Forgot password?** and completing the MFA challenge.
*   **Service Desk Unlock:** If the 30-minute window has passed and the account remains locked, or if the employee cannot complete the MFA challenge, the Identity Team will unlock the account after an identity check.

##### 3. MFA Enrollment or Device Issues
Employees must have a registered MFA method (mobile app, SMS, or hardware key) to access the system. If you have recently changed phones or reinstalled the authenticator app, you must re-register your device via the **Profile Settings** menu on the Halcyon portal before attempting to log in.

#### Step-by-Step: Unlocking Your Account

Follow these steps if you see a "Account Locked" message after multiple failed login attempts.

1.  Wait 30 minutes from the time of the last failed attempt. The system will not allow unlocking before this period elapses.
2.  Navigate to the Halcyon login page.
3.  Click **Forgot password?** below the sign-in fields.
4.  Complete the MFA challenge using your registered method (push notification, code, or hardware key).
5.  Enter a new password that meets the complexity requirements (minimum 12 characters, including one number and one special character).
6.  Click **Submit**. You should now be redirected to the Halcyon dashboard.

#### Step-by-Step: Registering a New MFA Device

If you have a new phone or have reset your authenticator app:

1.  Log in to the Halcyon portal using your current credentials.
2.  Click your profile picture in the top-right corner and select **Profile Settings**.
3.  Scroll to the **Security** section and click **Manage MFA devices**.
4.  Select **Add a new device**.
5.  Choose your method (Mobile app is recommended) and follow the on-screen instructions to scan the QR code or enter the phone number.
6.  Test the new device by clicking **Send test code**.
7.  Click **Save** to confirm the changes.

#### When to Contact IT

Contact the IT Service Desk if:
*   The account remains locked after 30 minutes have passed since the last failed attempt.
*   You are unable to complete the MFA challenge due to a lost or unregistered device.
*   You do not receive the unlock code or push notification after selecting **Forgot password?**.
*   You suspect your account has been compromised.

**IT Service Desk contact:** ext. 4410 (external +1-555-0140)


---

## KB-0003

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Halcyon SSO (single sign-on): common problems and quick fixes
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-03-04

#### 1. Account locked after too many failed logins

If you see the error message **“Account temporarily locked. Try again in 30 minutes.”** you have exceeded the maximum allowed login attempts.

- **What happened:** Halcyon SSO locks an account after **5 failed attempts within 15 minutes**.
- **How to fix it:** Wait exactly 30 minutes from the lockout timestamp. After the lockout period ends, attempt to sign in again. Ensure your credentials are correct before submitting.

#### 2. Unlocking your own account (MFA required)

Employees can unlock their account directly from the self-service portal, provided they have successfully completed MFA.

- **Steps:**
  1. Go to the Halcyon employee portal at `portal.halcyon-freight.example`.
  2. Click **“Forgot password?”** or **“Unlock account.”**
  3. Complete the MFA prompt (push notification, SMS code, or authenticator app).
  4. Once verified, you will be prompted to create a new password.
  5. Submit the new password to restore access.

*If you do not have access to your registered MFA device or have not set up MFA, skip to section 3.*

#### 3. When the self-service portal is not an option

If the self-service unlock flow fails or you cannot complete MFA, the account must be unlocked by the Identity Team.

- **Contact the IT Service Desk** and be prepared to verify your identity using your Halcyon employee ID and a secondary authentication method (e.g., registered phone number or security question).
- The service desk will unlock the account once identity is confirmed. There is no way to bypass the 30-minute lockout timer; waiting is required if the account was locked by the system.

#### When to contact IT

Contact the IT Service Desk if:
- You have waited 30 minutes and still cannot sign in.
- The self-service unlock portal does not accept your MFA prompt.
- You are unsure whether your account is locked or if there is a different authentication issue.

**Note:** Account lockouts are tracked per device and per IP address. If multiple employees share a workstation, ensure each user logs out completely before the next person attempts to sign in.


---

## KB-0013

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### How to use Warehouse Wi-Fi (HLC-OPS)
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-03-04

#### Connecting your scanner

1.  Ensure your handheld device is powered on and within range of the warehouse access points.
2.  Navigate to the **Settings** menu on your device.
3.  Select **Wi-Fi** and confirm the toggle is set to **On**.
4.  Look for the network named **HLC-OPS**. Tap to connect.
5.  When prompted, enter your Halcyon employee badge number as the password. The system will validate credentials against the Halcyon directory.
6.  Once connected, open the primary application. If the home screen does not load within 30 seconds, toggle Airplane mode off and back on to refresh the network interface.

#### Troubleshooting connection errors

*   **Error: "Auth Failed"**: Verify that your badge number is entered correctly. If the error persists, restart the device and repeat steps 1–5.
*   **Error: "No IP Address"**: Ensure you are connected to **HLC-OPS** and not **HLC-GUEST**. **HLC-GUEST** is for internet browsing only and does not provide access to warehouse management systems. Vouchers for **HLC-GUEST** are available at the front desk; these are valid for 24 hours.
*   **Error: "Certificate Mismatch"**: This indicates a firmware issue on the device. Contact the IT Service Desk at ext. 4410 to schedule a software update.

#### When to contact IT

Contact the IT Service Desk at **ext. 4410** (external: +1-555-0140) if:
*   You are unable to connect to **HLC-OPS** after following the steps above.
*   Your device displays a persistent **Auth Failed** error after a restart.
*   You require a **HLC-GUEST** voucher for personal internet use.


---

## KB-0023

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Label printing (Zebra ZT411): common problems and quick fixes

Audience: all
Owner: IT Service Desk
Last reviewed: 2026-01-15

#### Printer not responding

1. Verify the printer is powered on; the power LED should be solid green. If the LED is off, check the power cable at the wall outlet and the printer rear panel.
2. Confirm the network cable is seated firmly; a loose RJ45 connection will cause the printer to drop off the Halcyon network. If using Wi‑Fi, ensure the SSID "Halcyon-Warehouse" is selected and the signal strength is at least three bars.
3. Open the **Printers & Faxes** control panel on your workstation. Look for "ZT411 (Halcyon)". If the status reads **Offline**, right‑click and select **Use Printer Online**.
4. Print a **Self‑Test** label: hold the **Feed** button until the green LED flashes, then release. The printer should eject a calibration label. If it does not, proceed to the "Paper jam" section.

#### Paper jam

1. Open the top cover and the media sensor door. Remove any torn label strips gently—do not pull on the sensor flags.
2. Inspect the media sensor window (located inside the door). Use a can of compressed air to blow out dust; a dirty sensor will trigger false jam errors.
3. Reload labels: press the **Release** lever, slide the label roll onto the spindle, and adjust the side guides to match the label width. Close the cover firmly; the printer will auto‑sense the label length.
4. Print a test label to confirm the jam is cleared.

#### "Error 50C: Printhead Open"

1. This error means the printhead is not fully seated. Grasp the printhead release lever and push the printhead until it clicks into place.
2. Close the printhead cover. The error should clear automatically; print a self‑test label to verify.

#### When to contact IT

If the printer remains offline after checking power, network, and the self‑test, or if error messages persist (e.g., **Error 507: Head Open** or **Error 50E: Supply Low**), submit a ticket to the IT Service Desk via the Halcyon portal. Include the printer’s serial number (located on the rear label) and the exact error text.


---

## KB-0029

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### How to use RouteLine TMS (transport management)
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-07-13

#### Logging in and selecting a shipment

Open the RouteLine TMS web portal or the mobile app on your handheld device. Enter your Halcyon credentials (username and password). If this is your first login, complete the multi-factor authentication prompt sent to your Halcyon email.

Once logged in, navigate to the **Shipments** module. Use the filter bar to locate the desired shipment by PO number, customer name, or PRO number. Click the shipment row to open the detail view.

#### Creating a new outbound load

To create a new outbound load, click the **Create Load** button in the top-right corner.

1.  Select **Outbound** as the load type.
2.  Enter the origin warehouse code (e.g., **WH-01** for the El Paso facility) and the destination code.
3.  Input the total piece count and weight. The system will auto-calculate the estimated cubic volume.
4.  Assign a driver from the drop-down list or search by driver ID.

Click **Save**. The system will generate a unique Load ID. Note this ID for future reference.

#### Adding pallets and pieces

With the load open, go to the **Pallets** tab. Click **Add Pallet**.

*   Scan the pallet barcode using the handheld device, or manually enter the pallet ID.
*   Enter the number of cases on the pallet.
*   Repeat until all pallets for the load are entered.

If you receive an **Error 402: Duplicate Pallet ID**, verify the pallet is not already assigned to another active load. Remove the pallet from the previous load before re-adding.

#### Scheduling and dispatch

Once all pallets are added, navigate to the **Schedule** tab. Select a preferred pickup date and time window. Click **Submit for Dispatch**.

RouteLine will validate the load against carrier capacity. If the carrier rejects the load, a pop-up will display the reason (e.g., "Weight exceeds carrier limit"). Correct the details and resubmit.

#### Exporting documentation

To generate the Bill of Lading (BOL), go to the **Documents** tab and click **Generate BOL**. The PDF will download to your device. Print or email the BOL to the driver and customer as required.

---

##### When to contact IT

Contact the IT Service Desk at **ext. 4410** (external: +1-555-0140) if you experience:

*   Persistent login failures or locked accounts.
*   Error messages that prevent saving or submitting loads (e.g., "System timeout during load creation").
*   Missing or corrupted PDF documentation.
*   Issues accessing the mobile app on company-provided devices.


---

## KB-0032

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### RouteLine TMS (transport management): frequently asked questions
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-08-11

#### What is RouteLine TMS?

RouteLine TMS is the transport management system used by Halcyon Freight for planning, executing, and tracking shipments between the US and Mexico. It handles carrier selection, rate confirmation, load tendering, and real-time status updates.

#### How do I log in?

1. Open a supported web browser (Chrome or Edge recommended).
2. Navigate to `tms.halcyon-freight.example`.
3. Enter your Halcyon Active Directory credentials.
4. Complete the multi-factor authentication prompt sent to your registered device.

#### How do I create a new shipment?

1. From the **Dashboard**, click **Create Shipment**.
2. Select the **Origin** and **Destination** from the dropdown menus. For US/Mexico lanes, ensure the correct customs broker is selected.
3. Enter the **Piece Count**, **Weight**, and **Dimensions**.
4. Click **Search Carriers**. RouteLine will display available carriers based on the lane and weight class.
5. Select a carrier and click **Confirm Rate**.
6. Review the tender details and click **Submit Shipment**.

#### How do I check a shipment status?

1. Use the **Search** bar at the top of the Dashboard.
2. Enter the **PO Number**, **BOL Number**, or **Pro Number**.
3. The shipment card will display the current status: *Pending, In Transit, Customs Hold, or Delivered*.
4. Click the shipment link to view the detailed timeline and driver messages.

#### How do I generate a BOL?

1. Open the desired shipment from the **Shipments** list.
2. Click **Actions** → **Generate BOL**.
3. Verify the recipient address and commodity details.
4. Click **Print** or **Email BOL** to the carrier.

#### When to contact IT

Contact the IT Service Desk if you experience:
- Inability to log in due to locked account or MFA failure.
- Missing carrier options in the search results.
- System errors displaying "RouteLine Unavailable" or "Database Timeout."
- Discrepancies in shipment data that cannot be resolved through the UI.

**Support Hours:** 24x7 for P1/P2; 6:00-22:00 Central for everything else.


---

## KB-0039

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### LedgerOne ERP (finance): common problems and quick fixes
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-04-15

#### Session timeout during data entry
When entering invoices or bills for more than 20 minutes without saving, the system logs you out automatically. Any unsaved changes are lost.

**Fix:**  
1. Click **Save** every 10–15 minutes when working on long forms.  
2. If timed out, log back in via the **Login** link at the top-right corner.  
3. Re-enter the lost data and save immediately.

#### "Invalid vendor number" error on AP invoices
The Accounts Payable module requires a valid vendor ID. If you type a number that does not exist in the vendor master, the save will fail.

**Fix:**  
1. Verify the vendor number on the purchase order or vendor contract.  
2. Use the **Lookup** magnifying glass icon next to the Vendor field to search the active vendor list.  
3. Select the correct vendor from the results and continue.

#### Browser compatibility warnings
LedgerOne runs best on the current versions of Chrome, Edge, or Firefox. Using outdated browsers may cause missing buttons or garbled screens.

**Fix:**  
1. Check the browser version via **Help > About** in your browser menu.  
2. If the version is older than the current release, click **Update** or reinstall the browser.  
3. Clear the cache (Ctrl+Shift+Delete) if screens remain broken after an update.

#### Missing tabs or grayed-out fields
Certain tabs (e.g., *Attachments*, *Notes*) are role-dependent. If you do not have the required permission, the tab will be absent or the fields will appear gray.

**Fix:**  
1. Confirm your Halcyon role with your supervisor.  
2. If you believe you should have access, submit a ticket to the IT Service Desk with your employee ID and the specific tab name.

#### When to contact IT
Contact the IT Service Desk if:  
- You receive an error message not listed here (note the exact text).  
- You are locked out of the system and cannot log in after resetting your password.  
- A required tab or field is missing and you have verified your role.  

Ticket submission: use the **ServiceNow** portal or email itdesk@halcyon-freight.example.


---

## KB-0042

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Troubleshooting Email and Teams (Microsoft 365)
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-05-10

#### Common Issues and Fixes

##### 1. Unable to send or receive emails
If emails are stuck in the Outbox or not arriving, first check the **Send/Receive** group on the ribbon. Click **Send/Receive** and select **Send All**. 

If a specific message fails with the error *"5.7.700 Unable to send. Outlook is offline or working in Cached Exchange Mode"*, ensure you are connected to the network. Look at the bottom-right corner of the Outlook window; it should display **Connected to Microsoft 365**. If it says **Working Offline**, click **Send/Receive** > **Work Offline** to toggle it off.

For attachments that will not upload, verify the file size does not exceed **25 MB**. If the file is larger, use **OneDrive** to share a link instead of attaching the file directly.

##### 2. Teams notifications not appearing
Missing notifications in Microsoft Teams are usually a client setting issue. Open Teams and click your profile picture at the top right. Select **Settings** > **Notifications**. 

Ensure that **Show banner and email** is selected for **New posts** and **Mentions**. If notifications still fail, try restarting the Teams application entirely. Close Teams from the system tray (Windows) or dock (Mac), then reopen it from the Start menu.

##### 3. "Mailbox full" or sending limits reached
When Outlook displays a warning that the mailbox is full, you must free up space before sending new messages. Delete items from the **Deleted Items** folder and empty the folder permanently.

If you receive a warning that you have reached the **send limit** (typically 10,000 recipients per day for Halcyon Freight accounts), wait 24 hours before attempting to send again. Do not attempt to create multiple messages to bypass this limit, as the system may temporarily suspend the account.

#### Reporting Phishing and Unwanted Email

Halcyon Freight takes security seriously. If you receive a suspicious email:

1.  Select the message in Outlook.
2.  Click the **Report phish** button on the ribbon.
3.  Alternatively, forward the email as an attachment to **phish@halcyon-freight.example**.

Do not click links or download attachments from suspected phishing messages until IT has cleared them.

#### When to contact IT

Contact the IT Service Desk if:

*   You are locked out of your account after multiple password attempts.
*   You suspect your account has been compromised (e.g., sent items you did not write).
*   Email sync issues persist after trying the steps above.
*   You need a new mailbox archive or storage quota increase.

**Phone:** ext. 4410 (external: +1-555-0140)

**Portal:** Submit a request in the Halcyon Freight Service Portal; the mailbox owner's manager must approve the request before IT can proceed.


---

## KB-0058

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Troubleshooting EDI gateway (customer ASNs and orders)
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-08-08

#### Overview
Halcyon Freight’s EDI gateway processes customer Advanced Shipping Notices (ASNs) and purchase orders. This guide covers the most common issues encountered when the gateway fails to ingest documents or returns errors. If you are a warehouse associate using a handheld device, begin with the "Device Connectivity" section. Tier 2 App Support handles configuration and backend failures.

#### Device Connectivity
1. Verify the handheld is connected to the warehouse Wi‑Fi network. The SSID should be `Halcyon-Warehouse-5G`.
2. Confirm the device has a valid IP address (10.20.x.x range). If the IP starts with 169.254, the DHCP lease has expired; reconnect to the network.
3. Open the EDI Companion app. If the login screen does not appear, force‑close the app and relaunch.
4. Attempt to sync. A successful sync displays "Last sync: <timestamp>" at the bottom of the home screen.

#### ASN Ingestion Failures
**Symptom:** The system returns error code `EDI-4001: Invalid functional group separator.`

1. Check the inbound ASN file in the EDI Manager (`C:\EDI\Inbound\ASN`).
2. Verify the file name follows the pattern `ASN_YYYYMMDD_<CustomerCode>.edi`. Incorrect naming will cause the gateway to reject the file.
3. Open the file in a text editor. Look for stray line breaks or missing ISA segments. The ISA1 segment must contain the value `00` in the first position.
4. If the file appears corrupt, delete it and request a resend from the customer via the portal.

#### Order Processing Errors
**Symptom:** Purchase orders are not converting to warehouse tasks.

1. Navigate to **Logistics > EDI > Order Queue** in the web portal.
2. Filter by status `Pending` or `Error`.
3. Select the affected order. The detail pane will display one of the following messages:
   - `EDI-5012: Missing carrier ID` — assign a carrier in the transport tab before proceeding.
   - `EDI-5020: Invalid SKU` — confirm the SKU exists in the Halcyon inventory master.
4. Correct the discrepancy and click **Process**. The order status should change to `Active`.

#### When to contact IT
- The error persists after following the steps above.
- You receive an unexpected error code not listed in this article (e.g., `EDI-9999`).
- The EDI Manager service is stopped; check Services.msc, but do not restart it without Tier 2 approval.
- A customer reports a missing ASN and the inbound folder is empty.

**IT Service Desk:** ext. 4410 (external +1-555-0140)


---

## KB-0063

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: it-staff -->
### Active Directory support runbook (L2)

**Audience:** it-staff  
**Owner:** IT Operations  
**Last reviewed:** 2026-08-06  

---

#### 1. Scope and Objectives

This runbook provides Level 2 (L2) support engineers with standardized procedures for troubleshooting and resolving common Active Directory (AD) incidents affecting Halcyon Freight operations. All AD services are owned by the Identity Team; L2 engineers act as the first line of escalation and must follow the procedures outlined below before submitting a ticket to Tier 3.

**Primary goals:**
- Restore user access and group memberships.
- Replicate changes across domain controllers.
- Validate DNS and Kerberos functionality.
- Maintain audit compliance for privilege changes.

---

#### 2. Common Incident Scenarios

| Symptom | Likely Cause | Initial Action |
| :--- | :--- | :--- |
| User cannot log on to a workstation ("The trust relationship between this workstation and the primary domain failed") | Stale computer account password or disconnected device | Rejoin the device to the domain or reset the computer account password. |
| "Account disabled" error during login | Account disabled due to inactivity or security policy | Enable the account and verify the last logon timestamp. |
| Group membership not propagating to applications | Replication lag or improper group scope | Force replication and verify group scope (Global vs Universal). |
| Slow logon times or missing Group Policy Objects (GPOs) | FSMO role failure or SYSVOL replication issue | Check the health of the Primary Domain Controller (PDC) emulator. |

---

#### 3. Troubleshooting Procedure

##### 3.1. Environment Verification

1.  Confirm the engineer's workstation is joined to the `HALCYON-FREIGHT.COM` domain.
2.  Open **Active Directory Users and Computers (ADUC)**.
3.  Verify connectivity by pinging the PDC emulator FQDN (e.g., `pdc.halcyon-freight.com`).
    *   *If ping fails:* Check DNS resolution on the local resolver. Ensure the NIC is configured to point to an internal AD DNS server.

##### 3.2. User Account Unlock/Reset

**Scenario:** A user reports an expired password or locked account.

1.  Launch **Active Directory Users and Computers**.
2.  Locate the affected user object.
3.  Right-click the user and select **Reset Password**.
    *   *Note:* A reset will invalidate any cached credentials. Advise the user to log off and log back on immediately.
4.  If the account is locked out, right-click the user and select **Unlock Account**.
5.  Verify the change by attempting a login on a domain-joined workstation.

##### 3.3. Group Membership Management

**Scenario:** A user claims they are missing access to a shared folder or application.

1.  Open **Active Directory Users and Computers**.
2.  Navigate to the user's properties > **Member Of** tab.
3.  Add the user to the required security group (e.g., `HALCYON-FREIGHT-IT-Support`).
4.  **Critical Step:** Open a PowerShell session on a domain controller and run the following command to force immediate replication and update the user's tokenGroups:
    ```powershell
    Update-ADAccountAuthorization -Identity "CN=<username>,OU=Users,DC=halcyon-freight,DC=com"
    ```
5.  Instruct the user to run `gpupdate /force` on their workstation.

##### 3.4. Computer Account Troubleshooting

**Scenario:** A workstation is unable to authenticate.

1.  In **ADUC**, locate the computer object associated with the failing workstation (identified by the computer name).
2.  Right-click the computer object and select **Reset Account**.
3.  On the affected workstation, run the following command in an elevated Command Prompt:
    ```cmd
    netdom resetpwd /s:pdc.halcyon-freight.com /ud:halcyon-freight\adminuser /pd:password
    ```
4.  Reboot the workstation and attempt login.

---

#### 4. Replication and FSMO Health

If multiple users or domains report issues, replication latency may be the root cause.

1.  Open **Active Directory Sites and Services**.
2.  Navigate to the **Inter-Site Transports** folder.
3.  Right-click **IP SMTP** and select **Connect**. This forces an immediate connection between sites.
4.  Use **Repadmin** to verify replication health:
    ```cmd
    repadmin /showrepl
    repadmin /showobjmeta /syncall
    ```
5.  If the **PDC Emulator** is unstable, reference the Identity Team's FSMO maintenance schedule before initiating a role transfer.

---

#### 5. When to Contact IT (Employee-Facing)

*   **If you have tried the steps above and the issue persists**, please submit a ticket via the Halcyon Freight Service Portal.
*   **If you observe unusual account activity**, such as unauthorized group additions or password changes, report immediately to the Security Operations Center (SOC).
*   **If you are a new hire and your AD account has not been provisioned** within 24 hours of your start date, contact your manager to alert the Identity Team.

---

*End of runbook*


---

## KB-0066

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: it-staff -->
### Stratus WMS (warehouse management) support runbook (L2)
**Audience:** it-staff
**Owner:** IT Operations
**Last reviewed:** 2026-07-15

#### 1. Overview
Stratus WMS is the primary warehouse management system supporting Halcyon Freight’s cross-border operations between the United States and Mexico. This runbook provides L2 support engineers with procedures for diagnosing, troubleshooting, and resolving common WMS incidents. All procedures assume the engineer has active directory credentials and access to the Stratus application server farm.

#### 2. Common Incident Categories

##### 2.1 Session Timeouts and Re-Authentication
Symptom: Users are unexpectedly logged out of Stratus WMS, or the interface displays a "Session expired" banner.

1.  Verify the user's workstation time is synchronized with the domain time server (time.windows.com).
2.  Check the Stratus Application Log (`C:\Program Files\Stratus\Logs\WMSApp.log`) for `WARN` entries related to `SecurityTokenException`.
3.  If the token cache is corrupted, navigate to `Settings > User Profile > Security` within the WMS client and select **Re-authenticate**.
4.  If the issue persists for multiple users, restart the **Stratus Application Service** via the Services MMC snap-in.

##### 2.2 "Weight Mismatch" Error on Shipment Manifest
Symptom: The system rejects a shipment manifest with the error: `STR-4021: Weight discrepancy detected. Discrepancy > 2% of declared gross weight.`

1.  Open the shipment record in the **Manifest** module.
2.  Navigate to the **Commodities** tab.
3.  Compare the **System Gross Weight** field against the **Scale Ticket** PDF attached to the record.
4.  If a discrepancy is found, update the **Actual Weight** field and click **Recalculate**.
5.  **Note:** If the weight difference exceeds 5%, the system will lock the record and require a supervisor override code (ESC-9921) to proceed.

##### 2.3 Customs Declaration Validation Failures
Symptom: Inability to generate the CFDI (Mexican tax invoice) or US Customs export filing.

1.  Verify the **Partner Record** in the **Integrations** module is set to the correct country code (US = "0840", MX = "484").
2.  Check the **HS Code** field for the selected commodity. Invalid codes will trigger `ERR-CFDI-7701: Invalid tax classification`.
3.  Ensure the **Origin Country** dropdown matches the physical location of the goods. A mismatch will cause the validation engine to fail.
4.  If the error `STR-CFDI-991: SAT endpoint unreachable` appears, confirm internet connectivity and that the SAT proxy service is running on the DMZ gateway.

#### 3. Diagnostic Steps

##### 3.1 Database Connectivity Check
1.  Open a command prompt with administrative privileges.
2.  Ping the database server instance: `ping stratus-db.halcyonfreight.local`.
3.  Run the connectivity test utility located at `C:\Stratus\Tools\DBTest.exe`.
4.  If the test fails, verify the SQL Server Browser service is running and that the firewall rule for port 1433 is enabled for the L2 support subnet.

##### 3.2 Performance Degradation
1.  Navigate to **System Health** > **Performance Monitor**.
2.  Review the CPU and Memory utilization graphs for the `W3WP` process.
3.  If CPU is consistently > 80%, identify the blocking process via **Task Manager** > **Details** tab. Look for long-running queries associated with the `Reports` module.
4.  Schedule heavy report generation for off-peak hours (22:00–06:00 local time) to prevent impact on live warehouse operations.

#### 4. When to Contact Tier 3
Contact the Tier 3 Database Administration team if any of the following conditions are met:
*   The Stratus WMS database is in a suspect mode or requires a rollback.
*   Data corruption is suspected in the `ShipmentHeader` or `InventoryBalance` tables.
*   SSL certificate expiration is detected on the Stratus gateway (certificates expire annually on 2026-12-01).
*   Network latency between the US and MX data centers exceeds 150ms, impacting real-time inventory sync.


---

## KB-0073

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Password policy
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-02-10

#### Overview
Halcyon Freight requires all employees to maintain a strong, unique password for system access. This policy applies to every user, including warehouse staff logging in on handheld devices at the dock. Passwords protect sensitive shipment data, customs documentation, and internal routing systems.

#### Requirements
- **Length:** Minimum of 14 characters.
- **Expiry:** No scheduled expiry. Passwords remain valid indefinitely unless a compromise is suspected.
- **Failure lockout:** Five failed attempts within a 15‑minute window will lock the account for 30 minutes.

#### Creating a new password
1. Navigate to the Halcyon Freight employee portal at `portal.halcyon-freight.example`.
2. Click **Login**, then select **Forgot password?** or **Account settings** if you are already signed in.
3. Verify your identity using your Halcyon email address and the multi‑factor authentication (MFA) prompt sent to your registered device.
4. Enter a new password that is at least 14 characters long. Include a mix of uppercase letters, lowercase letters, numbers, and special characters (e.g., `! @ # $ % ^ & * ( ) - _ + =`).
5. Re‑enter the password to confirm.
6. Click **Submit**. You will receive a confirmation email once the password has been updated.

#### Changing an existing password
1. Log in to the Halcyon Freight portal.
2. Go to **Account settings** > **Security** tab.
3. Select **Change password**.
4. Provide your current password, then enter a new 14‑character password following the complexity rules above.
5. Confirm the new password and click **Save changes**.
6. If MFA is active, approve the push notification or code to finalize the update.

#### Lockout procedure
If you see the error message **“Account locked – too many failed attempts. Try again in 30 minutes.”**:
- Wait exactly 30 minutes from the moment the lockout began.
- After the waiting period, attempt to log in again.
- Remember that only five attempts are allowed per 15‑minute window. Spacing your attempts helps avoid a second lockout.

#### When to contact IT
Contact the IT Service Desk if:
- You suspect your password has been compromised or you notice unfamiliar account activity.
- Your account remains locked after 30 minutes.
- You have forgotten your password and the self‑service reset is not functioning.
- You encounter any error messages not listed in this guide.

You can reach the IT Service Desk via the **Help** icon in the portal or by emailing `itdesk@halcyon-freight.example`. Provide your full name, employee ID, and a brief description of the issue.


---

## KB-0074

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Multi-factor authentication policy
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-09-11

#### Purpose
Halcyon Freight requires multi-factor authentication (MFA) to protect employee accounts and company data. This policy applies to all staff, including warehouse personnel accessing systems via handheld devices.

#### MFA Methods
Halcyon MFA supports two approved verification methods:

1.  **Push notification** to the Halcyon Authenticator app.
2.  **6-digit passcode** generated within the Halcyon Authenticator app.

SMS text messages are **not** accepted as an MFA method. If a device cannot receive push notifications, the user must generate a 6-digit passcode from the app.

#### Enrollment
New employees complete MFA enrollment during onboarding. The IT Service Desk provisions the Halcyon Authenticator app on the work device. Users must register at least one verification method before accessing Halcyon systems.

#### Manager approval and identity check
Access to certain sensitive functions requires a manager’s approval plus an identity check. This two-step verification ensures that only authorized personnel perform high-risk actions.

##### Step 1 – Manager approval
The employee opens a ticket in the Halcyon Service Portal and selects **“Request manager approval.”** The system sends a notification to the employee’s direct manager. The manager reviews the request and clicks **“Approve.”** If the manager is unavailable, the employee must escalate to the department head.

##### Step 2 – Identity check
After approval, the employee must complete an identity check. This involves two actions:

1.  **Badge ID scan:** The employee scans their Halcyon badge using the handheld device’s scanner. The system verifies the ID against the employee database.
2.  **Callback verification:** The system initiates a callback to the phone number on file. The employee answers the call and follows the automated prompts to confirm their identity.

Both the badge scan and the callback must succeed before the request is granted. If either step fails, the employee must restart the process from Step 1.

#### When to contact IT
Employees should contact the IT Service Desk in the following situations:

*   The Halcyon Authenticator app fails to generate a passcode or push notification.
*   An employee loses their registered device and needs to re-enroll MFA.
*   A manager does not receive the approval notification within 15 minutes.
*   The callback to the phone number on file fails repeatedly.
*   An employee notices suspicious activity on their Halcyon account.

The IT Service Desk is available Monday–Friday, 06:00–22:00 Central Time. Contact via the internal chat portal or call the main help line.


---

## KB-0075

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### How to reset your MFA device
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-09-03

#### Overview
Multi-Factor Authentication (MFA) protects Halcyon Freight’s systems and data. If you are locked out or need to enroll a new device, follow the steps below. You must have manager approval and complete an identity check before IT can proceed.

#### When manager approval is required
1. **Notify your direct manager** that you need an MFA reset.  
2. The manager must approve the request via email or the internal ticketing system, referencing your full name and employee ID.  
3. Wait for the manager’s confirmation before contacting IT.

#### Identity verification
Once manager approval is confirmed, you must verify your identity in person or over the phone.

* **Badge check:** Present your Halcyon employee badge to the IT technician. The badge ID must match the name on the approval ticket.  
* **Phone callback:** IT will call the phone number on file. Answer the call and confirm that you are the account owner. The service desk calls you back on the phone number on file. If the number on file is outdated, submit a change request through HR before proceeding.

#### Self‑service reset (if enrolled in the portal)
If you still have access to the Halcyon employee portal:

1. Log in to the portal at [portal.halcyon-freight.example](https://portal.halcyon-freight.example).  
2. Navigate to **Security Settings** → **MFA Management**.  
3. Select **Reset MFA device**.  
4. Follow the on‑screen prompts to scan a new QR code with your authenticator app.  
5. Save the recovery codes provided and store them in a secure location.

#### IT‑assisted reset
If you are locked out of the portal or prefer hands‑on help:

1. Submit a ticket to the IT Service Desk via the internal portal or email **itdesk@halcyon-freight.example**.  
2. Include your employee ID, the reason for the reset, and the manager’s approval reference number.  
3. An IT technician will verify your badge ID and place a callback to the phone number on file.  
4. After successful verification, the technician will either guide you through a self‑service reset or remotely enroll a new device for you.  
5. Test the new device by logging into a Halcyon system (e.g., the TMS or WMS) and completing the MFA prompt.

#### When to contact IT
Contact the IT Service Desk if:
- You cannot access the self‑service portal.  
- Your manager has approved the reset, but you fail the identity verification step.  
- You receive an unexpected MFA prompt or suspect your account has been compromised.  

**IT Service Desk:** ext. 4410 (external: +1-555-0140)


---

## KB-0076

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Unlocking a locked account

**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-07-03

#### Why accounts lock

Halcyon Freight security policy locks a user account after 5 failed authentication attempts within a 15‑minute window. The lockout duration is 30 minutes. This measure protects sensitive shipment data from unauthorized access.

#### Unlocking your own account (MFA enabled)

If your Halcyon portal is configured for Multi‑Factor Authentication, you can restore access without contacting the service desk.

1. Open the Halcyon login page in your web browser.
2. Enter your username and click **Continue**.
3. When the **“Account locked”** message appears, select the **“Unlock account”** link.
4. You will be prompted for your second factor. Complete the MFA challenge (push notification, SMS code, or authenticator app code).
5. After successful verification, the system will unlock your account immediately. Log in with your usual credentials.

#### Unlocking your own account (no MFA)

Employees whose portal does not require MFA must wait for the automatic timeout or contact the Service Desk.

1. Wait at least 30 minutes from the moment the lockout was triggered. The lock expires automatically after this period.
2. Attempt to log in again after the waiting period.

#### When to contact IT Service Desk

Contact the IT Service Desk if:

* You have waited the full 30‑minute lockout period and still cannot log in.
* You do not have access to your second factor (e.g., lost phone, no MFA setup).
* You are a warehouse staff member using a handheld device and the lockout prevents you from scanning shipments.

The Service Desk will verify your identity before unlocking the account. Be prepared to provide your full name, employee ID, and the last four digits of your Halcyon‑associated phone number.

---


---

## KB-0078

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### New hire IT onboarding
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-05-19

#### 1. Accounts are provisioned automatically

Once HR submits the hire in PeopleHub, the IT provisioning system triggers account creation. Accounts are created 3 business days before the start date once HR submits the hire in PeopleHub. You do not need to submit a separate request.

#### 2. Credential requirements

Your username will match your employee ID. Passwords must be 14 characters and include at least one uppercase letter, one lowercase letter, and one number. Do not reuse your previous passwords.

#### 3. First sign-in

On your first day, use the Halcyon portal at portal.halcyon-freight.example. Select “New User” and enter your employee ID and the temporary password sent to your personal email. You will be prompted to set a new password that meets the 14-character requirement.

#### 4. Role-based access

After password reset, access is granted based on your job function. Warehouse staff receive access to the WMS mobile app and the timekeeping system. Office staff gain access to SharePoint, Outlook, and the TMS dashboard.

#### 5. Hardware distribution

Laptops and handheld devices are shipped to your start location 2 business days before your start date. If you do not receive your device by end of business on your start date, contact your manager, who will escalate to IT.

#### 6. Multi-factor authentication

All Halcyon systems require MFA. When prompted, open the Microsoft Authenticator app on your phone and approve the push notification. If you do not have a smartphone, request a hardware token from the IT Service Desk during your first week.

#### 7. Security baseline

Ensure your work device has the latest Windows updates installed. Run the “Halcyon Security Scan” shortcut on the desktop weekly. If the scan reports “Critical Remediation Required,” contact IT immediately.

#### When to contact IT

- You cannot log in to the portal 24 hours after your start date.
- You receive an error message stating “Account not found” or “Password expired.”
- Your handheld device fails to connect to the Halcyon Wi‑Fi network after two restart attempts.
- You suspect a phishing email or notice unauthorized activity on your account.

**IT Service Desk:** submit a ticket via the Halcyon portal or email itdesk@halcyon-freight.example.


---

## KB-0080

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Requesting a shared mailbox
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-02-20

#### Purpose
Halcyon Freight employees may require access to a shared mailbox to coordinate with cross-dock partners, customs brokers, or regional operations. This article outlines the approved process for requesting and gaining access to these mailboxes via the Halcyon portal.

#### When to contact IT
Contact the IT Service Desk if you do not see the **Request Shared Mailbox** button in the portal, or if you encounter the error message: *"Unable to process request. Please verify your employment status in the HR system and try again within 24 hours."* Do not attempt to create the mailbox independently.

#### Request Process
Follow these steps to request access:

1.  Log in to the **Halcyon Employee Portal** using your corporate credentials.
2.  Navigate to the **IT Services** section in the main menu.
3.  Select **Request Shared Mailbox** from the available service options.
4.  Search for the mailbox by entering the **mailbox name** or the **owner's full name** in the search field. Note that mailboxes are named using the format `shared-[department]@halcyon-freight.example` (e.g., `shared-customs@halcyon-freight.example`).
5.  Select the correct mailbox from the dropdown results.
6.  The system will prompt you to enter a **business justification**. Provide a concise description of why access is required (e.g., "Required for daily coordination with Laredo customs brokers for shipment X12345").
7.  Submit the request.

#### Approval Workflow
Once submitted, the request enters the approval queue. **The mailbox owner's manager must approve the request** before access is granted. You will receive a notification in the portal once the request is approved. If the manager declines, you will be notified with a reason code; you may then consult your own manager for alternative solutions.

#### Important Notes
*   Access to the shared mailbox is granted automatically within four hours of manager approval.
*   Do not share your corporate credentials with other employees to access shared mailboxes. Each user must log in using their own Halcyon credentials.
*   If you require access to a mailbox that does not follow the naming convention listed above, contact the IT Service Desk for assistance.


---

## KB-0085

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Guest Wi-Fi for visitors and drivers
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-02-04

#### Purpose
Halcyon Freight provides guest Wi-Fi to ensure visitors and drivers can communicate with dispatch, access navigation apps, and complete required paperwork while on-site. This network is isolated from the corporate VLAN to protect operational systems.

#### Eligibility
- **Visitors**: All non-employee guests, including sales representatives, delivery partners, and government officials.
- **Drivers**: Professional drivers with a valid Bill of Lading (BOL) or active dispatch assignment.

#### Network SSIDs and Access
The Halcyon Freight campus broadcasts two guest SSIDs. Employees must not connect personal devices to these networks.

| SSID | Access Type | Duration |
| :--- | :--- | :--- |
| **HLC-GUEST** | Internet only | 24-hour vouchers from the front desk |
| **HLC-DRIVER** | Internet + dispatch portal | Tied to BOL number; expires 72 hours after assignment close |

##### HLC-GUEST
This SSID provides internet access only. It is the default network for all visitors who do not have a commercial driver’s license or active dispatch assignment. Vouchers are issued at the security front desk and are valid for 24 hours from the time of issuance.

##### HLC-DRIVER
This SSID provides internet access and a direct link to the Halcyon Freight dispatch portal. Drivers use this network to update statuses, access electronic proof of delivery (ePOD), and communicate with warehouse staff. Access is granted via a voucher that references the driver’s BOL number.

#### How to Connect

##### For Visitors (HLC-GUEST)
1.  On the device, navigate to the Wi-Fi settings menu.
2.  Select the network named **HLC-GUEST**.
3.  Open a web browser. The Halcyon Freight guest portal will redirect to the authentication page automatically.
4.  Click **Request Voucher**.
5.  Enter the visitor’s full name and the purpose of the visit (e.g., "Courier pickup").
6.  Click **Generate**. The system will display a 24-hour voucher code.
7.  Share the voucher code with the visitor. They must enter this code on their device to gain access.
8.  The connection will terminate automatically after 24 hours.

##### For Drivers (HLC-DRIVER)
1.  On the device, navigate to the Wi-Fi settings menu.
2.  Select the network named **HLC-DRIVER**.
3.  Open a web browser. The Halcyon Freight driver portal will redirect to the authentication page.
4.  Enter the driver’s BOL number in the **BOL Reference** field.
5.  Click **Authenticate**. The system validates the BOL against the dispatch system.
6.  If valid, the device will connect to the network and gain access to the dispatch portal.
7.  The connection remains active for 72 hours after the associated BOL status changes to "Delivered" or "Closed."

#### Troubleshooting Common Issues

##### "No Internet" after connecting to HLC-GUEST
1.  Verify the device is connected to **HLC-GUEST** and not **HLC-DRIVER**.
2.  Ensure the voucher code entered is correct and has not expired (vouchers expire 24 hours after issuance).
3.  If the portal does not load, clear the browser cache and try a different browser (Chrome or Edge are recommended).

##### "Invalid BOL" error on HLC-DRIVER
1.  Double-check the BOL number for typos.
2.  Ensure the BOL status is not "Cancelled."
3.  If the BOL is correct but the error persists, the driver may not be assigned to the load in the TMS. Contact the dispatch office.

##### Portal Redirect Loop
1.  Forget the network in Wi-Fi settings and reconnect.
2.  Restart the device’s network stack.
3.  If the issue continues, submit a ticket to the IT Service Desk.

#### When to contact IT
Submit a ticket to the IT Service Desk if:
*   A guest is unable to connect after following the steps above.
*   A driver receives a persistent "Invalid BOL" error for a load that is active in the TMS.
*   The guest portal fails to load on multiple devices.

*Last reviewed: 2026-02-04*


---

## KB-0092

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Remote work and travel IT guide
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-05-01

#### 1. Device eligibility and baseline

- **Office laptops and desktops** are pre-configured for Halcyon’s corporate network. Do not modify firewall, proxy, or security settings unless explicitly directed by IT.
- **Warehouse handhelds** run custom logistics software only. These devices **never use a VPN** and have no access to corporate email or file shares. Treat them as isolated terminals.
- **Personal devices** (phones, tablets, home laptops) may be used for Halcyon email and apps **only** if they meet the minimum security baseline: OS version 12+ (macOS) or 13+ (Windows), active antivirus, and the latest security patches installed.

#### 2. Connecting from home or while traveling

1. Verify you are on a trusted network. Public Wi‑Fi (airports, cafes, hotels) **must** be routed through the Halcyon VPN.
2. Open the Halcyon VPN client (“Halcyon Secure Tunnel”). If the connection fails, check that your device is not in “Airplane mode” and that the network allows outbound TCP port 443.
3. Once the VPN connects, open your web browser. You should be automatically redirected to the Halcyon SSO portal. If not, navigate to `https://sso.halcyon-freight.example`.
4. Log in with your Halcyon username and password.

#### 3. Multi‑factor authentication (MFA)

Halcyon requires MFA for all remote access. **SMS-based codes are disabled.**

- After entering your password on the SSO portal, the Halcyon MFA prompt will appear.
- Approve the push notification sent to your enrolled device (Halcyon Authenticator app).
- If the push notification fails, select the **“6‑digit passcode”** option and enter the code generated by the Authenticator app.
- **Do not** attempt to use a text message (SMS) code; this method is disabled company-wide.

#### 4. Travel‑specific precautions

- **Backup your work:** Before departing, ensure all Halcyon files are synced to your OneDrive for Business folder. Verify the sync status; a green checkmark indicates the file is up to date.
- **Device physical security:** Never leave a Halcyon‑issued laptop or phone unattended in a vehicle or public area. Use the built‑in cable lock when working in shared spaces.
- **Border crossings:** When crossing the US/Mexico border, declare any Halcyon‑owned equipment. Customs agents may request to inspect devices. Have your Halcyon asset tag visible and be prepared to unlock the device for a brief compliance check.
- **Time‑zone changes:** Your Halcyon calendar and email will adjust automatically. If you notice meeting times shifted incorrectly, restart the Outlook desktop client or the Outlook mobile app.

#### 5. When to contact IT

Contact the IT Service Desk if you experience any of the following:

- VPN will not connect after verifying network access.
- MFA push notification does not arrive or is rejected repeatedly.
- You suspect a device has been lost, stolen, or compromised.
- You receive an unexpected “unusual sign‑in” alert from the Halcyon SSO portal.
- Warehouse handhelds display errors beyond basic app crashes (e.g., missing database connectivity).

**IT Service Desk:** submit a ticket via the Halcyon portal or call 1‑800‑555‑HALY (available 24/7 for remote incidents).


---

## KB-0107

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Desbloquear una cuenta bloqueada
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-04-17

#### ¿Por qué se bloquea la cuenta?

Su cuenta se bloquea automáticamente después de **5 intentos fallidos dentro de un período de 15 minutos**. El bloqueo tiene una duración fija de **30 minutos** para fines de seguridad.

#### Desbloqueo autogestionado (Recomendado)

Si su cuenta está bloqueada, puede desbloquearla usted mismo desde cualquier dispositivo, incluidos los terminales portátiles de bodega.

1.  Abra el navegador web y vaya al portal de **Halcyon SSO** (https://sso.halcyon-freight.example).
2.  Ingrese su nombre de usuario y contraseña.
3.  Cuando aparezca el mensaje de **cuenta bloqueada**, haga clic en el enlace **"Desbloquear cuenta"**.
4.  Complete el desafío de **MFA** (Autenticación Multifactor) utilizando su dispositivo registrado (aplicación móvil o token).
5.  Una vez validado el MFA, su cuenta se desbloqueará instantáneamente y podrá acceder al sistema.

#### Cuando debe contactar al Servicio de TI

No intente desbloquear la cuenta si:

*   No recuerda su contraseña o credenciales de MFA.
*   El enlace "Desbloquear cuenta" no aparece o no funciona después de 30 minutos.
*   Recibe un mensaje de error inesperado durante el proceso.

En estos casos, contacte al **Servicio de Desk de TI** a través del portal de servicio. Un agente verificará su identidad y desbloqueará la cuenta manualmente.


---

## KB-0109

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Wi-Fi para visitantes y choferes
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-02-25

#### Propósito
Esta guía explica cómo conectar dispositivos personales a la red inalámbrica de Halcyon Freight. El personal de bodega, visitantes y choferes pueden usar estos pasos para acceder a internet en las instalaciones.

#### Redes disponibles

| Red | Uso | Credenciales |
| :--- | :--- | :--- |
| **HLC-OPS** | Acceso corporativo, sistemas internos y producción. | Credenciales de dominio de Halcyon. |
| **HLC-GUEST** | Internet solo. No acceso a recursos corporativos. | Vouchers de 24 horas emitidos en el mostrador de recepción. |

> **Nota:** Los choferes que accedan por primera vez deben dirigirse al área de recepción para solicitar un voucher de 24 horas. El personal de bodega ya tiene credenciales de dominio y debe conectarse a **HLC-OPS**.

#### Pasos para conectar un dispositivo personal a HLC-GUEST

1.  En el dispositivo móvil, abre el menú de **Configuración** y selecciona **Wi-Fi**.
2.  Busca la red **HLC-GUEST** en la lista de disponibles.
3.  Toca la red para conectarse. Si se solicita una contraseña, ignórala; la autenticación se realiza mediante portal cautivo.
4.  Abre el navegador web (Safari, Chrome o similar). Deberías ser redirigido automáticamente a la página de login de Halcyon.
5.  Si el portal no aparece, ingresa manualmente: `https://guest.halcyon-freight.example`.
6.  Ingresa tu nombre y el número de voucher de 24 horas que obtuviste en el mostrador de recepción.
7.  Pulsa **Entrar**. La conexión se establecerá en unos segundos.

#### Pasos para personal de bodega (con credenciales de dominio)

1.  Abre el menú de **Configuración** y selecciona **Wi-Fi**.
2.  Selecciona **HLC-OPS**.
3.  Ingresa tu nombre de usuario y contraseña de Halcyon (formato: `HALCYON\usuario`).
4.  Acepta el certificado de seguridad si aparece un prompt.
5.  Verifica que la conexión muestre "Conectado" y que el acceso a intranet halcyonfunciona correctamente.

#### Solución de problemas comunes

| Problema | Causa posible | Acción |
| :--- | :--- | :--- |
| No se detecta HLC-GUEST | El Wi-Fi está desactivado o el avión está en modo avión. | Verifica que el Wi-Fi esté encendido y el modo avión desactivado. |
| Portal de login no carga | El dispositivo no tiene acceso a internet o DNS falló. | Reinicia el navegador o cambia a otra red (HLC-OPS si tienes credenciales). |
| "Credenciales inválidas" en HLC-OPS | Contraseña expirada o cuenta bloqueada. | Contacta al Service Desk o restablece la contraseña desde un terminal de la bodega. |

#### Cuándo contactar al IT Service Desk

Contacta al servicio de TI si:

*   No puedes conectarte a ninguna red después de seguir estos pasos.
*   Recibes el error "Certificado no válido" y no confías en la fuente.
*   El portal de HLC-GUEST solicita datos que no posees (por ejemplo, voucher expirado o inválido).
*   El personal de bodega no puede acceder a sistemas críticos después de ingresar sus credenciales.

El IT Service Desk está disponible de lunes a viernes, de 08:00 a 18:00, por medio del portal de tickets interno o extensión interna 233.


---

## KB-0111

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Impresoras de etiquetas Zebra ZT411: problemas comunes
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-11-06

#### Introducción
Esta guía aborda los problemas más frecuentes al operar las impresoras de etiquetas Zebra ZT411 ubicadas en los muelles de carga y áreas de picking. El objetivo es que el personal de almacén pueda resolver incidencias menores sin necesidad de escalar al equipo de TI, asegurando la continuidad del flujo de etiquetado para las operaciones de importación y exportación.

#### Problema 1: La impresora no imprime ni alimenta el etiquetado
Si la ZT411 no mueve el etiquetado al activar el botón de alimentación:

1.  Verifique que el cable de alimentación esté conectado firmemente tanto en la parte posterior de la impresora como en el tomacorriente de pared. Los conectores sueltos son la causa más común.
2.  Confirme que el interruptor de encendido lateral esté en la posición **ON**. El indicador LED en la parte frontal debe iluminarse en ámbar o verde.
3.  Si el LED no se enciende, intente un enchufe diferente o verifique el fusible del circuito en el panel eléctrico del muelle.
3.  **Acción:** Si el LED permanece apagado después de estos pasos, etiquete la impresora como "Fuera de servicio" y reporte el caso al portal de servicio interno.

#### Problema 2: Calidad de impresión deficiente (letras borrosas o franjas)
Cuando las etiquetas se imprimen pero el texto o los códigos de barras son ilegibles:

1.  Acceda al menú de utilidades de la impresora manteniendo presionado el botón **Feed** mientras enciende el equipo. Suelte el botón cuando el LED parpadee en ámbar.
2.  Navegue hasta la opción **Calibración de etiquetas** usando las flechas y seleccione **Ejecutar**. Esto alinea el sensor de marca negra.
3.  Verifique que el control deslizante de grosor de la etiqueta (ubicado a un costado de la impresora) esté ajustado al grosor real del rollo. Un ajuste incorrecto hace que la cabeza de impresión no haga contacto uniforme.
4.  Limpie la cabeza de impresión con un hisopo ligeramente empapado en alcohol isopropílico, eliminando residuos de etiqueta o adhesivo.

#### Problema 3: Errores de comunicación con el sistema WMS
Si las etiquetas no se generan desde el terminal handheld o el PC:

1.  Confirme que la impresora esté conectada a la red local (Ethernet) y que el cable no esté dañado.
2.  En el menú de la impresora, vaya a **Configuración de red** > **Estado de la interfaz**. Verifique que la dirección IP sea válida y que el estado diga "Conectado".
3.  En el handheld, valide que la impresora seleccionada en la configuración de etiquetas coincida con la dirección IP mostrada en la ZT411.
4.  **Acción:** Si la impresora aparece como "Sin respuesta" en el handheld después de reiniciar ambos dispositivos, contacte al área de Sistemas.

#### Cuando contactar a TI
Comuníquese con el Service Desk si:
*   La impresora no responde a ningún comando después de verificar alimentación y conexiones.
*   Los pasos de calibración y limpieza no mejoran la calidad de impresión.
*   Se presentan mensajes de error persistentes en la pantalla de la impresora que no se describen en esta guía.

Recuerde incluir el número de serie de la unidad (ubicado en la etiqueta posterior) al reportar el incidente para agilizar la diagnóstico.


---

## KB-0112

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Cómo contactar a la mesa de servicio de TI

Audience: all  
Owner: IT Service Desk  
Last reviewed: 2026-03-08

#### Resumen rápido

Si necesita ayuda con hardware, software, accesos o conectividad, este es el procedimiento correcto. La mesa de servicio de TI está disponible 24 horas al día, 7 días a la semana para incidentes críticos (P1/P2), y en horario de oficina para solicitudes generales.

#### ¿Cuándo contactar a TI?

Contacte al equipo de TI en los siguientes casos:

- **Fallos de hardware:** Computadoras, escáneres, impresoras o dispositivos móviles que no encienden o presentan fallos físicos.
- **Accesos y permisos:** Solicitud de nuevas credenciales, restablecimiento de contraseñas o ajustes de rol en los sistemas corporativos.
- **Conectividad:** Problemas para conectarse a la red Wi-Fi de la oficina o a la red VPN desde un sitio remoto.
- **Solicitudes de software:** Instalación, actualización o configuración de aplicaciones autorizadas.
- **Errores del sistema:** Mensajes de error inesperados en los sistemas de gestión o en el portal de empleados.

**No contacte a TI para:** Solicitudes de mantenimiento de equipos, preguntas sobre procesos de almacén o dudas de recursos humanos. Estos equipos tienen canales propios.

#### Pasos para abrir un ticket

Siga estos pasos para crear una solicitud formal:

1.  Inicie sesión en el **portal de empleados** usando su nombre de usuario y contraseña corporativa.
2.  En el menú principal, seleccione la opción **“Soporte y Servicios”**.
3.  Haga clic en el botón **“Abrir nuevo ticket”**.
4.  Seleccione la categoría adecuada (por ejemplo, **Hardware**, **Software** o **Accesos**).
5.  Complete el formulario con:
    -   **Título:** Describa el problema de forma clara y breve (ej. “Impresora etiquetas no imprime”).
    -   **Descripción:** Incluya el error exacto, el número de activo del equipo y los pasos para reproducir el problema.
    -   **Urgencia:** Seleccione **Alta** si el problema detiene operaciones críticas (P1/P2), de lo contrario elija **Media** o **Baja**.
6.  Adjunte capturas de pantalla del error o fotos del dispositivo si es posible.
7.  Haga clic en **“Enviar”**. Recibirá un número de ticket por correo electrónico.

#### Canales de contacto

##### Teléfono y chat (Disponible 24x7 para P1/P2)

-   Marque desde un teléfono interno: **ext. 4410**.
-   Desde fuera de la empresa, marque: **+1 555 0140**.
-   El personal de turno responderá en minutos para incidentes de prioridad alta.

##### Correo electrónico

-   Para solicitudes no urgentes, envíe un mensaje a **support@halcyon-freight.example**.
-   Include siempre el número de ticket si está respondiendo a una notificación anterior.

##### Portal web

-   Acceda al **Centro de ayuda** en la intranet para ver el estado de sus tickets, artículos de autoayuda y horarios de atención.

#### ¿Qué esperar después de abrir el ticket?

-   Recibirá una confirmación automática en su correo electrónico.
-   Un técnico revisará la solicitud en el horario correspondiente.
-   Para incidentes P1/P2, se le contactará dentro de los **30 minutos** durante las 24 horas.
-   Para otros casos, la respuesta ocurrirá en un plazo de **24 a 48 horas hábiles** en horario central (6:00 a 22:00, zona central).

Gracias por seguir este procedimiento. Ayuda a mantener nuestros sistemas operativos y a su productividad.


---

## KB-0114

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Política de contraseñas
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-07-27

#### 1. Requisitos básicos

Las contraseñas de Halcyon Freight deben tener **14 caracteres**. No hay expiración programada; las contraseñas solo deben cambiarse si hay sospecha de compromiso.

Para crear una contraseña válida, cumpla con los siguientes criterios:

*   **Longitud:** Exactly 14 characters. No más, no menos.
*   **Complejidad:** Debe contener al menos un carácter de tres de las siguientes categorías:
    *   Mayúsculas (A-Z)
    *   Minúsculas (a-z)
    *   Números (0-9)
    *   Símbolos (ej. `! @ # $ % ^ & * ( ) - _ + =`)
*   **Prohibido:** No utilice su nombre de usuario, el nombre de la empresa o secuencias obvias como "12345678901234".

#### 2. Cambiar su contraseña (Portal de Autoatención)

Siga estos pasos para actualizar su contraseña si ha olvidado la actual o sospecha un compromiso:

1.  Abra su navegador y acceda al portal de **Halcyon Auth** en `https://auth.halcyon-freight.example`.
2.  Inicie sesión con sus credenciales actuales.
3.  En el menú lateral izquierdo, seleccione **"Configuración de seguridad"**.
4.  Haga clic en el botón **"Cambiar contraseña"**.
5.  **Campo "Nueva contraseña":** Ingrese una nueva cadena de exactamente **14 caracteres** que cumpla con los requisitos de complejidad mencionados arriba.
6.  **Campo "Confirmar contraseña":** Repita la nueva contraseña exactamente.
7.  Haga clic en **"Guardar cambios"**.

Si la nueva contraseña no cumple con el requisito de 14 caracteres, el sistema mostrará el error: `"Password must be exactly 14 characters long."`. Si no contiene caracteres de tres categorías, aparecerá: `"Password must contain characters from at least three categories."`.

#### 3. Buenas prácticas

*   **No reutilice** contraseñas entre sistemas personales y de Halcyon.
*   **No comparta** sus credenciales con colegas. Si necesita acceso temporal, solicite un perfil de servicio al IT Service Desk.
*   **No escriba** sus contraseñas en notas adhesivas o documentos sin cifrar.

#### 4. Cuando contactar a TI

Contacte al **IT Service Desk** si experimenta lo siguiente:

*   Bloqueo de cuenta después de 5 intentos fallidos de inicio de sesión.
*   Recibo de la notificación: `"Suspicious activity detected. Password reset required."`
*   Duda sobre si una contraseña cumple con los requisitos de 14 caracteres y complejidad.
*   Pérdida del token MFA o acceso bloqueado a la aplicación móvil de Halcyon.

Para solicitar asistencia, envíe un ticket a través del portal interno o llame al número general de soporte corporativo.


---

## KB-0115

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Site IT quick guide: Dallas DC
Audience: all
Owner: IT Service Desk
Last reviewed: 2026-09-10

#### Connecting a warehouse scanner to HLC-OPS

1.  Power on the device. If the screen shows "No Network," proceed to step 2. If it connects automatically to HLC-OPS, skip to step 4.
2.  Tap the Wi-Fi icon in the top-right corner.
3.  Select **HLC-OPS** from the list. Enter your Halcyon badge ID when prompted.
4.  Open the **Halcyon Ops** app. Verify the status light at the top of the screen is green.
    *   *If the light is red or the app fails to launch, hold the power button for 8 seconds. When the menu appears, select **Restart**. If the device still will not join HLC-OPS, swap it at the shift lead's spare-device cage.*

#### Accessing the internet as a guest

1.  On your personal device, open the Wi-Fi settings.
2.  Select the network named **HLC-GUEST**.
3.  Open a web browser. You will be redirected to the Halcyon guest portal.
4.  Click **Request 24-hour voucher**.
5.  Enter your name and badge number. The voucher code will display on screen; save or email it to yourself.
6.  The connection will remain active for 24 hours from the time of issuance.

#### Restarting a frozen tablet

If a handheld device becomes unresponsive:

1.  Press and hold the power button for exactly 8 seconds.
2.  Release the button. The screen will fade to black.
3.  Wait 10 seconds, then press the power button again to turn the device back on.
4.  Follow the steps in the "Connecting a warehouse scanner to HLC-OPS" section to re-establish the network connection.

#### When to contact IT

Contact the IT Service Desk at ext. 4410 (external +1-555-0140) if:
*   A device fails to connect to HLC-OPS after a restart.
*   You need a new 24-hour HLC-GUEST voucher and the portal is not loading.
*   A scanner’s battery does not hold a charge beyond two hours.

*Do not attempt to open the device casing or modify network settings beyond the steps listed above.*


---

## KB-0126

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Site IT quick guide: Savannah Port Cross-Dock
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-09-05

#### 1. Log in to a handheld device
1. Power on the scanner by pressing the side button.
2. When the Halcyon logo appears, swipe up from the bottom of the lock screen.
3. Tap the **HLC-OPS** network profile.
4. Enter your Halcyon badge number (no prefixes) and your Windows password.
5. Tap **Sign in**. The device should display "HLC-OPS Connected" in the top-right corner.

#### 2. Connect a tablet to HLC-GUEST Wi‑Fi
1. Open the tablet’s Settings app.
2. Select **Wi‑Fi** and choose **HLC-GUEST** from the list.
3. Open a web browser; you will be redirected to the Halcyon guest portal.
4. Click **Request 24‑hour voucher** and enter your badge number.
5. The voucher code will appear on screen; save it for reference. Internet access is now active for 24 hours.

#### 3. Restart a frozen scanner
If a scanner becomes unresponsive:
1. Press and **hold the power button for 8 seconds** until the screen goes black.
2. Wait two seconds, then press the power button briefly to turn the device back on.
3. If the device fails to rejoin the **HLC-OPS** network, proceed to the shift lead’s spare‑device cage and swap the unit.

#### When to contact IT
Contact the IT Service Desk at ext. **4410** (external +1-555-0140) if:
- A scanner will not connect to **HLC-OPS** after a restart.
- The guest Wi‑Fi voucher fails to generate.
- Hardware damage is suspected (cracked screen, missing stylus).


---

## KB-0134

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Site IT quick guide: Louisville DC
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-01-12

#### 1. Power on and select network
Press the power button for 3 seconds until the Halcyon logo appears.  
When the Wi‑Fi prompt opens, tap **HLC-GUEST**.  
Enter the voucher code from the front desk (valid for 24 hours) and tap **Connect**.

#### 2. Launch the warehouse app
From the home screen tap the **HLC-OPS** icon (orange box with a scanner symbol).  
If the icon is missing, swipe down to open the app drawer, then select **HLC-OPS** from the list.

#### 3. Log in
- **Username:** your Halcyon badge number (no prefixes).  
- **Password:** your standard Halcyon network password.  
Tap **Sign in**.  
If you see the error **“Invalid credentials”**, verify caps‑lock is off and retry. After three failed attempts, the account will lock for 5 minutes.

#### 4. Scan a device to pair
1. Tap the **Scan** button at the bottom of the HLC-OPS dashboard.  
2. Aim the scanner at the serial label on the back of the handheld (format: `HLC-XXXXX`).  
3. When the beep sounds, tap **Pair** on the screen.  
The device will now sync with the warehouse management system.

#### 5. Restarting a frozen handheld
If the screen freezes or the app crashes:
1. Press and **hold the power button for 8 seconds** until the screen goes black.  
2. Wait 2 seconds, then press the power button briefly to turn the device back on.  
3. If the device does not re‑join HLC‑OPS automatically, proceed to the shift lead’s spare‑device cage and swap the unit.

#### When to contact IT
- The device won’t power on after holding the button for 8 seconds.  
- HLC‑OPS fails to launch or displays **“Connection timeout”** after three retry attempts.  
- You receive the error **“HLC‑OPS license expired”**—do not attempt to update; submit a ticket to the Service Desk.  
- Any physical damage to the scanner or housing.

*For immediate help, call the IT Service Desk at ext. 4410 (external +1-555-0140) or visit the kiosk in the main lobby.*


---

## KB-0146

<!-- SYNTHETIC · author: nemotron-3.5-lightning · audience: all -->
### Guía rápida de TI: Nuevo Laredo Cross-Dock
**Audience:** all  
**Owner:** IT Service Desk  
**Last reviewed:** 2026-09-02

#### 1. Encendido y conexión inicial
1. Despega el escáner o dispositivo de mano de su base de carga.
2. Mantén presionado el botón de encendido durante **8 segundos** hasta que el indicador LED parpadee en amber.
3. Selecciona **Reiniciar** en el menú que aparece.
4. Una vez encendido, el dispositivo buscará automáticamente la red **HLC-OPS**.
5. Si el dispositivo no se conecta a **HLC-OPS** dentro de los 2 minutos, procede al paso 6.

#### 2. Emparejamiento manual (si el paso 1 falla)
1. Dirígete a **Configuración > Wi-Fi**.
2. Selecciona manualmente la red **HLC-OPS** de la lista disponible.
3. Ingresa el código de acceso que aparece en la pantalla del supervisor de turno.
4. Espera la confirmación de "Conexión exitosa".

#### 3. Problemas persistentes
Si el dispositivo muestra el error **"No se pudo unir a HLC-OPS"** después de intentar los pasos anteriores:
1. Retira el dispositivo de la zona de trabajo.
2. Dirígete a la **jaula de repuestos del lead de turno** (ubicada en el módulo de picking, pasillo 3).
3. Intercambia el dispositivo dañado por uno de los equipos disponibles.
4. Regresa al área de trabajo y verifica la conexión.

#### 4. Acceso a internet para visitas (HLC-GUEST)
1. Los conductores y proveedores que no tengan credenciales corporativas deben solicitar un voucher en el **mostrador de recepción**.
2. El personal de recepción generará un código de 24 horas para la red **HLC-GUEST**.
3. El visitante deberá seleccionar **HLC-GUEST** en el Wi-Fi y aceptar los términos del voucher para tener acceso.

---

##### ¿A quién contactar a TI?
Si el dispositivo no se conecta a **HLC-OPS** después del intercambio en la jaula de repuestos, o si presentas problemas con la red **HLC-GUEST**, comunícate con el **Service Desk** marcando **ext. 4410** (desde fuera: +1-555-0140).

