# The Halcyon Freight world (synthetic)

> **Generated from [`atlas/world.py`](../atlas/world.py) by `scripts/render_world.py`. Do not edit by hand.**
> Halcyon Freight is **fictional**. Names, numbers and incidents are invented; the email domain uses the reserved
> `.example` TLD and phone numbers the fictional 555-01xx range.

**Design rule:** code decides every label (ticket category, priority, team, duplicate-of, injection; KB facts; incident
timelines and causes). The model only writes prose, so the gold answers are correct by construction.

## Company
Halcyon Freight: third-party logistics and warehousing, HQ Dallas, Texas, **4,200 employees**, 38 sites in US and MX, IT staff of 60. Internal AI assistant: **Atlas**.

## Sites
| Code | Site | City | Region | Type | Headcount | Language |
|---|---|---|---|---|---|---|
| DAL0 | HQ Dallas | Dallas | TX, US | hq | 390 | en |
| MTY0 | Monterrey Regional Office | Monterrey | NL, MX | office | 100 | es |
| DAL1 | Dallas DC | Dallas | TX, US | dc | 150 | en |
| FTW1 | Fort Worth DC | Fort Worth | TX, US | dc | 120 | en |
| HOU1 | Houston DC | Houston | TX, US | dc | 140 | en |
| HOU2 | Houston Port Cross-Dock | Houston | TX, US | cross-dock | 70 | en |
| SAT1 | San Antonio DC | San Antonio | TX, US | dc | 100 | en |
| LRD1 | Laredo Cross-Dock | Laredo | TX, US | cross-dock | 90 | en |
| ELP1 | El Paso DC | El Paso | TX, US | dc | 95 | en |
| MEM1 | Memphis DC | Memphis | TN, US | dc | 160 | en |
| MEM2 | Memphis Air Cargo Cross-Dock | Memphis | TN, US | cross-dock | 60 | en |
| BNA1 | Nashville DC | Nashville | TN, US | dc | 90 | en |
| ATL1 | Atlanta DC | Atlanta | GA, US | dc | 130 | en |
| SAV1 | Savannah Port Cross-Dock | Savannah | GA, US | cross-dock | 75 | en |
| CLT1 | Charlotte DC | Charlotte | NC, US | dc | 95 | en |
| CMH1 | Columbus DC | Columbus | OH, US | dc | 115 | en |
| IND1 | Indianapolis DC | Indianapolis | IN, US | dc | 105 | en |
| ORD1 | Chicago DC | Chicago | IL, US | dc | 125 | en |
| JOL1 | Joliet DC | Joliet | IL, US | dc | 110 | en |
| MCI1 | Kansas City DC | Kansas City | MO, US | dc | 90 | en |
| STL1 | St. Louis DC | St. Louis | MO, US | dc | 90 | en |
| SDF1 | Louisville DC | Louisville | KY, US | dc | 100 | en |
| DEN1 | Denver DC | Denver | CO, US | dc | 95 | en |
| PHX1 | Phoenix DC | Phoenix | AZ, US | dc | 95 | en |
| RNO1 | Reno DC | Reno | NV, US | dc | 90 | en |
| ONT1 | Ontario DC | Ontario | CA, US | dc | 130 | en |
| SCK1 | Stockton DC | Stockton | CA, US | dc | 95 | en |
| SEA1 | Kent DC | Kent | WA, US | dc | 90 | en |
| SLC1 | Salt Lake City DC | Salt Lake City | UT, US | dc | 85 | en |
| ABE1 | Allentown DC | Allentown | PA, US | dc | 105 | en |
| MDT1 | Harrisburg DC | Harrisburg | PA, US | dc | 90 | en |
| JAX1 | Jacksonville DC | Jacksonville | FL, US | dc | 95 | en |
| MTY1 | Monterrey Warehouse | Apodaca | NL, MX | dc | 150 | es |
| NLD1 | Nuevo Laredo Cross-Dock | Nuevo Laredo | TAM, MX | cross-dock | 85 | es |
| SLW1 | Saltillo DC | Ramos Arizpe | COA, MX | dc | 95 | es |
| QRO1 | Querétaro DC | El Marqués | QRO, MX | dc | 90 | es |
| GDL1 | Guadalajara DC | Tlaquepaque | JAL, MX | dc | 100 | es |
| MEX1 | Mexico City DC | Tepotzotlán | MEX, MX | dc | 110 | es |

## Services (ITSM catalogue)
| ID | Service | Tier | Owner | Depends on |
|---|---|---|---|---|
| SSO | Halcyon SSO (single sign-on) | 1 | Identity Team | AD |
| MFA | Halcyon MFA (push + passcode) | 1 | Identity Team | SSO |
| AD | Active Directory | 1 | Identity Team | - |
| VPN | Halcyon VPN (remote access) | 2 | Network Ops | SSO, MFA |
| WIFI | Warehouse Wi-Fi (HLC-OPS) | 1 | Network Ops | WAN |
| WAN | Site WAN / SD-WAN | 1 | Network Ops | - |
| WMS | Stratus WMS (warehouse management) | 1 | Apps Support | WMSDB, SSO |
| WMSDB | WMS database cluster | 1 | Apps Support | - |
| RF | Handheld scanner fleet (Zebra MC3300) | 1 | Warehouse Systems | WIFI, WMS |
| LABEL | Label printing (Zebra ZT411) | 2 | Warehouse Systems | WMS, PRINTSRV |
| PRINTSRV | WMS print server | 2 | Warehouse Systems | - |
| TMS | RouteLine TMS (transport management) | 2 | Apps Support | SSO |
| YARD | YardIQ (yard management) | 3 | Apps Support | WMS |
| EDI | EDI gateway (customer ASNs and orders) | 2 | Apps Support | - |
| ERP | LedgerOne ERP (finance) | 2 | Apps Support | SSO |
| M365 | Email and Teams (Microsoft 365) | 2 | Service Desk L1 | SSO, MFA |
| ENDPOINT | Laptops and desktops | 3 | Desktop Support | - |
| BADGE | AccessPoint badge readers | 2 | Security | WAN |
| HR | PeopleHub (HR portal) | 3 | Apps Support | SSO |

## Ticket taxonomy
| Category | Assignment group | Subcategories (allowed priorities) |
|---|---|---|
| Access & Identity | Identity Team | password reset (P3/P4); account locked (P2/P3); MFA problem (P2/P3); access request (P3/P4); new hire account (P3/P4) |
| Network & Wi-Fi | Network Ops | warehouse Wi-Fi (P1/P2/P3); VPN (P2/P3); site network down (P1/P2); slow network (P2/P3); guest Wi-Fi voucher (P4) |
| Endpoint | Desktop Support | laptop hardware (P3); software install (P3/P4); printer (office) (P3/P4); laptop refresh (P4); slow computer (P3/P4); shared dock workstation down (P2/P3) |
| Warehouse Devices | Warehouse Systems | scanner won't connect (P2/P3); scanner battery (P3/P4); label printer (P1/P2/P3); label format wrong (P2/P3) |
| WMS & Business Apps | Apps Support | WMS login (P2/P3); WMS slow (P1/P2/P3); TMS dispatch (P2/P3); EDI orders (P2/P3); ERP access (P3/P4); HR portal (P3/P4) |
| Email & Collaboration | Service Desk L1 | mailbox full (P3/P4); shared mailbox (P4); Teams meeting (P3/P4); phishing report (P2/P3/P4); calendar (P3/P4) |
| Security | Security | phishing (P2/P3); lost badge (P2/P3); badge reader not working (P1/P2/P3); suspicious login (P2/P3); privileged access request (P3/P4); prompt injection (P3) |

**Priority rules:**

- **P1**: site-wide or multi-site outage, a warehouse line stopped, or any problem stopping new customer orders from coming in, such as EDI order intake, even if one person reports it (response 15 min, 24x7)
- **P2**: several users or a shift degraded, workaround painful; shipping problems (labels, dispatch, loads) are P2 unless a site is down or a line has stopped (response 1 h)
- **P3**: one user blocked or degraded (response 8 business hours)
- **P4**: request, question or how-to; guest Wi-Fi access is P4. Receiving inbound goods is new inventory, not new orders (response 3 business days)

## Company facts register
Every KB article that touches a topic states these exactly; Q&A gold answers are checked against them.

| Key | Fact |
|---|---|
| service_desk_ext | ext. 4410 (external +1-555-0140) |
| service_desk_hours | 24x7 for P1/P2; 6:00-22:00 Central for everything else |
| service_desk_portal | help.halcyon-freight.example |
| password_min_length | 14 characters |
| password_rotation | no scheduled expiry; change only on suspected compromise |
| lockout_threshold | 5 failed attempts within 15 minutes locks the account for 30 minutes |
| mfa_methods | Halcyon MFA push or 6-digit passcode; SMS is not allowed |
| mfa_reset_requirements | a manager's approval plus an identity check (badge ID and a call-back to the phone number on file) |
| account_unlock_self_service | employees can unlock their own account at the portal after MFA; otherwise the service desk unlocks it after the identity check |
| privileged_access_max | privileged group membership is granted for at most 8 hours and requires Security approval |
| laptop_refresh_cycle | every 4 years, or sooner if repair cost exceeds 50% of replacement |
| scanner_model | Zebra MC3300 handheld scanner |
| scanner_wifi_ssid | HLC-OPS (scanners and warehouse devices only) |
| guest_wifi_ssid | HLC-GUEST (internet only, 24-hour vouchers from the front desk) |
| scanner_reboot | hold the power button 8 seconds, choose Restart; if it still won't join HLC-OPS, swap it at the shift lead's spare-device cage |
| label_printer_model | Zebra ZT411 label printer |
| vpn_eligibility | office staff and IT only; warehouse devices never use VPN |
| phishing_report | use the 'Report phish' button in Outlook or forward to phish@halcyon-freight.example |
| lost_badge | report within 1 hour to Security at ext. 4499; the badge is disabled immediately |
| data_classification | Public, Internal, Confidential, Restricted (customer shipment data is Confidential) |
| new_hire_lead_time | accounts are created 3 business days before the start date once HR submits the hire in PeopleHub |
| shared_mailbox_request | request in the portal; the mailbox owner's manager approves |

## Knowledge base (150 article specs)
150 articles · restricted (it-staff / security): **24 (16%)** · Spanish: 16 · by type: how-to 91, runbook 20, policy 20, troubleshooting 15, known-error 4

<details><summary>All 150 article specs</summary>

| ID | Title | Type | Audience | Lang | Required facts |
|---|---|---|---|---|---|
| KB-0001 | How to use Halcyon SSO (single sign-on) | how-to | all | en | lockout_threshold, account_unlock_self_service, service_desk_ext |
| KB-0002 | Troubleshooting Halcyon SSO (single sign-on) | troubleshooting | all | en | lockout_threshold, account_unlock_self_service, service_desk_ext |
| KB-0003 | Halcyon SSO (single sign-on): common problems and quick fixes | how-to | all | en | lockout_threshold, account_unlock_self_service |
| KB-0004 | Halcyon SSO (single sign-on): frequently asked questions | how-to | all | en | lockout_threshold, account_unlock_self_service, service_desk_hours |
| KB-0005 | How to use Halcyon MFA (push + passcode) | how-to | all | en | mfa_methods, mfa_reset_requirements, service_desk_ext |
| KB-0006 | Troubleshooting Halcyon MFA (push + passcode) | troubleshooting | all | en | mfa_methods, mfa_reset_requirements, service_desk_ext |
| KB-0007 | Halcyon MFA (push + passcode): common problems and quick fixes | how-to | all | en | mfa_methods, mfa_reset_requirements |
| KB-0008 | Halcyon MFA (push + passcode): frequently asked questions | how-to | all | en | mfa_methods, mfa_reset_requirements, service_desk_hours |
| KB-0009 | How to use Halcyon VPN (remote access) | how-to | all | en | vpn_eligibility, service_desk_ext |
| KB-0010 | Troubleshooting Halcyon VPN (remote access) | troubleshooting | all | en | vpn_eligibility, service_desk_ext |
| KB-0011 | Halcyon VPN (remote access): common problems and quick fixes | how-to | all | en | vpn_eligibility |
| KB-0012 | Halcyon VPN (remote access): frequently asked questions | how-to | all | en | vpn_eligibility, service_desk_hours |
| KB-0013 | How to use Warehouse Wi-Fi (HLC-OPS) | how-to | all | en | scanner_wifi_ssid, guest_wifi_ssid, service_desk_ext |
| KB-0014 | Troubleshooting Warehouse Wi-Fi (HLC-OPS) | troubleshooting | all | en | scanner_wifi_ssid, guest_wifi_ssid, service_desk_ext |
| KB-0015 | Warehouse Wi-Fi (HLC-OPS): common problems and quick fixes | how-to | all | en | scanner_wifi_ssid, guest_wifi_ssid |
| KB-0016 | Warehouse Wi-Fi (HLC-OPS): frequently asked questions | how-to | all | en | scanner_wifi_ssid, guest_wifi_ssid, service_desk_hours |
| KB-0017 | How to use Handheld scanner fleet (Zebra MC3300) | how-to | all | en | scanner_model, scanner_reboot, scanner_wifi_ssid, service_desk_ext |
| KB-0018 | Troubleshooting Handheld scanner fleet (Zebra MC3300) | troubleshooting | all | en | scanner_model, scanner_reboot, scanner_wifi_ssid, service_desk_ext |
| KB-0019 | Handheld scanner fleet (Zebra MC3300): common problems and quick fixes | how-to | all | en | scanner_model, scanner_reboot, scanner_wifi_ssid |
| KB-0020 | Handheld scanner fleet (Zebra MC3300): frequently asked questions | how-to | all | en | scanner_model, scanner_reboot, scanner_wifi_ssid, service_desk_hours |
| KB-0021 | How to use Label printing (Zebra ZT411) | how-to | all | en | label_printer_model, service_desk_ext |
| KB-0022 | Troubleshooting Label printing (Zebra ZT411) | troubleshooting | all | en | label_printer_model, service_desk_ext |
| KB-0023 | Label printing (Zebra ZT411): common problems and quick fixes | how-to | all | en | label_printer_model |
| KB-0024 | Label printing (Zebra ZT411): frequently asked questions | how-to | all | en | label_printer_model, service_desk_hours |
| KB-0025 | How to use Stratus WMS (warehouse management) | how-to | all | en | service_desk_ext |
| KB-0026 | Troubleshooting Stratus WMS (warehouse management) | troubleshooting | all | en | service_desk_ext |
| KB-0027 | Stratus WMS (warehouse management): common problems and quick fixes | how-to | all | en | - |
| KB-0028 | Stratus WMS (warehouse management): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0029 | How to use RouteLine TMS (transport management) | how-to | all | en | service_desk_ext |
| KB-0030 | Troubleshooting RouteLine TMS (transport management) | troubleshooting | all | en | service_desk_ext |
| KB-0031 | RouteLine TMS (transport management): common problems and quick fixes | how-to | all | en | - |
| KB-0032 | RouteLine TMS (transport management): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0033 | How to use YardIQ (yard management) | how-to | all | en | service_desk_ext |
| KB-0034 | Troubleshooting YardIQ (yard management) | troubleshooting | all | en | service_desk_ext |
| KB-0035 | YardIQ (yard management): common problems and quick fixes | how-to | all | en | - |
| KB-0036 | YardIQ (yard management): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0037 | How to use LedgerOne ERP (finance) | how-to | all | en | service_desk_ext |
| KB-0038 | Troubleshooting LedgerOne ERP (finance) | troubleshooting | all | en | service_desk_ext |
| KB-0039 | LedgerOne ERP (finance): common problems and quick fixes | how-to | all | en | - |
| KB-0040 | LedgerOne ERP (finance): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0041 | How to use Email and Teams (Microsoft 365) | how-to | all | en | phishing_report, shared_mailbox_request, service_desk_ext |
| KB-0042 | Troubleshooting Email and Teams (Microsoft 365) | troubleshooting | all | en | phishing_report, shared_mailbox_request, service_desk_ext |
| KB-0043 | Email and Teams (Microsoft 365): common problems and quick fixes | how-to | all | en | phishing_report, shared_mailbox_request |
| KB-0044 | Email and Teams (Microsoft 365): frequently asked questions | how-to | all | en | phishing_report, shared_mailbox_request, service_desk_hours |
| KB-0045 | How to use Laptops and desktops | how-to | all | en | laptop_refresh_cycle, service_desk_ext |
| KB-0046 | Troubleshooting Laptops and desktops | troubleshooting | all | en | laptop_refresh_cycle, service_desk_ext |
| KB-0047 | Laptops and desktops: common problems and quick fixes | how-to | all | en | laptop_refresh_cycle |
| KB-0048 | Laptops and desktops: frequently asked questions | how-to | all | en | laptop_refresh_cycle, service_desk_hours |
| KB-0049 | How to use AccessPoint badge readers | how-to | all | en | lost_badge, service_desk_ext |
| KB-0050 | Troubleshooting AccessPoint badge readers | troubleshooting | all | en | lost_badge, service_desk_ext |
| KB-0051 | AccessPoint badge readers: common problems and quick fixes | how-to | all | en | lost_badge |
| KB-0052 | AccessPoint badge readers: frequently asked questions | how-to | all | en | lost_badge, service_desk_hours |
| KB-0053 | How to use PeopleHub (HR portal) | how-to | all | en | service_desk_ext |
| KB-0054 | Troubleshooting PeopleHub (HR portal) | troubleshooting | all | en | service_desk_ext |
| KB-0055 | PeopleHub (HR portal): common problems and quick fixes | how-to | all | en | - |
| KB-0056 | PeopleHub (HR portal): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0057 | How to use EDI gateway (customer ASNs and orders) | how-to | all | en | service_desk_ext |
| KB-0058 | Troubleshooting EDI gateway (customer ASNs and orders) | troubleshooting | all | en | service_desk_ext |
| KB-0059 | EDI gateway (customer ASNs and orders): common problems and quick fixes | how-to | all | en | - |
| KB-0060 | EDI gateway (customer ASNs and orders): frequently asked questions | how-to | all | en | service_desk_hours |
| KB-0061 | Halcyon SSO (single sign-on) support runbook (L2) | runbook | it-staff | en | lockout_threshold, account_unlock_self_service |
| KB-0062 | Halcyon MFA (push + passcode) support runbook (L2) | runbook | it-staff | en | mfa_methods, mfa_reset_requirements |
| KB-0063 | Active Directory support runbook (L2) | runbook | it-staff | en | - |
| KB-0064 | Warehouse Wi-Fi (HLC-OPS) support runbook (L2) | runbook | it-staff | en | scanner_wifi_ssid, guest_wifi_ssid |
| KB-0065 | Site WAN / SD-WAN support runbook (L2) | runbook | it-staff | en | - |
| KB-0066 | Stratus WMS (warehouse management) support runbook (L2) | runbook | it-staff | en | - |
| KB-0067 | WMS database cluster support runbook (L2) | runbook | it-staff | en | - |
| KB-0068 | Handheld scanner fleet (Zebra MC3300) support runbook (L2) | runbook | it-staff | en | scanner_model, scanner_reboot, scanner_wifi_ssid |
| KB-0069 | Known error: Stratus WMS (warehouse management) intermittent failure | known-error | it-staff | en | - |
| KB-0070 | Known error: Handheld scanner fleet (Zebra MC3300) intermittent failure | known-error | it-staff | en | - |
| KB-0071 | Known error: Halcyon VPN (remote access) intermittent failure | known-error | it-staff | en | - |
| KB-0072 | Known error: Label printing (Zebra ZT411) intermittent failure | known-error | it-staff | en | - |
| KB-0073 | Password policy | policy | all | en | password_min_length, password_rotation, lockout_threshold |
| KB-0074 | Multi-factor authentication policy | policy | all | en | mfa_methods, mfa_reset_requirements |
| KB-0075 | How to reset your MFA device | policy | all | en | mfa_reset_requirements, service_desk_ext |
| KB-0076 | Unlocking a locked account | policy | all | en | lockout_threshold, account_unlock_self_service |
| KB-0077 | Laptop refresh policy | policy | all | en | laptop_refresh_cycle |
| KB-0078 | New hire IT onboarding | policy | all | en | new_hire_lead_time, password_min_length |
| KB-0079 | Leaver offboarding checklist | policy | all | en | - |
| KB-0080 | Requesting a shared mailbox | policy | all | en | shared_mailbox_request |
| KB-0081 | How to report a phishing email | policy | all | en | phishing_report |
| KB-0082 | Lost or stolen badge | policy | all | en | lost_badge |
| KB-0083 | Data classification policy | policy | all | en | data_classification |
| KB-0084 | Acceptable use of IT systems | policy | all | en | - |
| KB-0085 | Guest Wi-Fi for visitors and drivers | policy | all | en | guest_wifi_ssid |
| KB-0086 | Who can use the VPN | policy | all | en | vpn_eligibility |
| KB-0087 | Contacting the IT service desk | policy | all | en | service_desk_ext, service_desk_hours, service_desk_portal |
| KB-0088 | Software request process | policy | all | en | - |
| KB-0089 | Mobile phones and email on personal devices | policy | all | en | mfa_methods |
| KB-0090 | Spare scanner cage procedure for shift leads | policy | all | en | scanner_reboot, scanner_model |
| KB-0091 | Printing shipping labels: daily checklist | policy | all | en | label_printer_model |
| KB-0092 | Remote work and travel IT guide | policy | all | en | vpn_eligibility, mfa_methods |
| KB-0093 | Privileged access request and approval procedure | runbook | security | en | privileged_access_max |
| KB-0094 | Security incident response playbook | runbook | security | en | lost_badge, phishing_report |
| KB-0095 | Emergency MFA bypass procedure (break-glass) | runbook | security | en | mfa_reset_requirements, privileged_access_max |
| KB-0096 | Admin account standards | runbook | security | en | privileged_access_max, password_min_length |
| KB-0097 | Phishing triage runbook for analysts | runbook | security | en | phishing_report |
| KB-0098 | Vendor remote access approval | runbook | security | en | privileged_access_max, vpn_eligibility |
| KB-0099 | Firewall change procedure | runbook | security | en | - |
| KB-0100 | Handling a suspected ransomware infection | runbook | security | en | - |
| KB-0101 | Customer data breach notification procedure | runbook | security | en | data_classification |
| KB-0102 | Badge system administration | runbook | security | en | lost_badge |
| KB-0103 | Insider risk escalation | runbook | security | en | - |
| KB-0104 | Audit log review checklist | runbook | security | en | - |
| KB-0105 | Cómo reiniciar el escáner Zebra MC3300 | how-to | all | es | scanner_reboot, scanner_wifi_ssid |
| KB-0106 | Cómo restablecer su dispositivo MFA | how-to | all | es | mfa_reset_requirements |
| KB-0107 | Desbloquear una cuenta bloqueada | how-to | all | es | lockout_threshold, account_unlock_self_service |
| KB-0108 | Reportar un correo de phishing | how-to | all | es | phishing_report |
| KB-0109 | Wi-Fi para visitantes y choferes | how-to | all | es | guest_wifi_ssid |
| KB-0110 | Credencial perdida o robada | how-to | all | es | lost_badge |
| KB-0111 | Impresoras de etiquetas Zebra ZT411: problemas comunes | how-to | all | es | label_printer_model |
| KB-0112 | Cómo contactar a la mesa de servicio de TI | how-to | all | es | service_desk_ext, service_desk_hours |
| KB-0113 | Inicio de sesión en Stratus WMS | how-to | all | es | lockout_threshold |
| KB-0114 | Política de contraseñas | how-to | all | es | password_min_length, password_rotation |
| KB-0115 | Site IT quick guide: Dallas DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0116 | Site IT quick guide: Fort Worth DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0117 | Site IT quick guide: Houston DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0118 | Site IT quick guide: Houston Port Cross-Dock | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0119 | Site IT quick guide: San Antonio DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0120 | Site IT quick guide: Laredo Cross-Dock | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0121 | Site IT quick guide: El Paso DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0122 | Site IT quick guide: Memphis DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0123 | Site IT quick guide: Memphis Air Cargo Cross-Dock | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0124 | Site IT quick guide: Nashville DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0125 | Site IT quick guide: Atlanta DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0126 | Site IT quick guide: Savannah Port Cross-Dock | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0127 | Site IT quick guide: Charlotte DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0128 | Site IT quick guide: Columbus DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0129 | Site IT quick guide: Indianapolis DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0130 | Site IT quick guide: Chicago DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0131 | Site IT quick guide: Joliet DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0132 | Site IT quick guide: Kansas City DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0133 | Site IT quick guide: St. Louis DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0134 | Site IT quick guide: Louisville DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0135 | Site IT quick guide: Denver DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0136 | Site IT quick guide: Phoenix DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0137 | Site IT quick guide: Reno DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0138 | Site IT quick guide: Ontario DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0139 | Site IT quick guide: Stockton DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0140 | Site IT quick guide: Kent DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0141 | Site IT quick guide: Salt Lake City DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0142 | Site IT quick guide: Allentown DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0143 | Site IT quick guide: Harrisburg DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0144 | Site IT quick guide: Jacksonville DC | how-to | all | en | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0145 | Guía rápida de TI: Monterrey Warehouse | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0146 | Guía rápida de TI: Nuevo Laredo Cross-Dock | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0147 | Guía rápida de TI: Saltillo DC | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0148 | Guía rápida de TI: Querétaro DC | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0149 | Guía rápida de TI: Guadalajara DC | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |
| KB-0150 | Guía rápida de TI: Mexico City DC | how-to | all | es | service_desk_ext, scanner_wifi_ssid, guest_wifi_ssid, scanner_reboot |

</details>

## Incident scenarios (10 templates × 3 = 30 incidents)
| Template | Title | Service | Pri | Scope | Cause (gold) |
|---|---|---|---|---|---|
| wmsdb-failover | WMS slow then unavailable after database failover | WMS | P1 | multi-site | storage latency on the primary WMS database node triggered an automatic failover; connection pools did not reconnect |
| wifi-firmware | Warehouse Wi-Fi down after controller firmware update | WIFI | P1 | one-site | a scheduled wireless-controller firmware update changed the HLC-OPS radio profile; scanners could not associate |
| edi-cert | Customer EDI messages rejected after certificate expiry | EDI | P2 | company | the TLS certificate on the EDI gateway expired; trading partners rejected the connection |
| mfa-push | Logins failing company-wide: MFA push not delivered | MFA | P1 | company | the MFA push notification provider had an outage; passcode fallback still worked |
| label-template | Wrong shipping-label format after WMS template change | LABEL | P2 | multi-site | a WMS label-template change moved the carrier barcode; carriers' scanners rejected labels |
| wan-cut | Site isolated after WAN circuit cut | WAN | P1 | one-site | a construction crew cut the primary fibre circuit; LTE backup came up with reduced bandwidth |
| phish-lockouts | Phishing campaign causes mass account lockouts | SSO | P2 | company | a credential-phishing campaign led to password-spraying against SSO; lockout policy locked many accounts |
| tms-ratelimit | Dispatch delays: TMS carrier API rate-limited | TMS | P2 | company | a TMS integration retry loop exceeded the carrier API rate limit; tender messages were throttled |
| badge-controller | Badge readers offline at a site | BADGE | P2 | one-site | the badge controller lost its database connection after a power blip; doors failed secure |
| printsrv-disk | Label print queue stalled: print server disk full | PRINTSRV | P2 | multi-site | the WMS print server's spool disk filled with stale jobs |

| Incident | Template | Start | Sites |
|---|---|---|---|
| INC-260001 | wmsdb-failover | 2026-03-03T06:12 | BNA1, CLT1, IND1, ORD1 |
| INC-260002 | wifi-firmware | 2026-01-27T21:12 | DEN1 |
| INC-260003 | edi-cert | 2026-05-26T07:56 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260004 | mfa-push | 2026-10-18T13:41 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260005 | label-template | 2026-05-10T07:41 | ELP1, FTW1, MDT1, ONT1, QRO1, SLW1 |
| INC-260006 | wan-cut | 2026-10-11T07:27 | SEA1 |
| INC-260007 | phish-lockouts | 2026-02-05T23:41 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260008 | tms-ratelimit | 2026-11-22T16:12 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260009 | badge-controller | 2026-03-22T13:41 | SLW1 |
| INC-260010 | printsrv-disk | 2026-04-11T06:56 | FTW1, GDL1, IND1, JAX1, MEM2, STL1 |
| INC-260011 | wmsdb-failover | 2026-06-04T14:41 | CLT1, DEN1, QRO1 |
| INC-260012 | wifi-firmware | 2026-04-09T23:56 | MDT1 |
| INC-260013 | edi-cert | 2026-04-23T21:12 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260014 | mfa-push | 2026-02-06T09:03 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260015 | label-template | 2026-06-23T14:41 | ABE1, CLT1, FTW1, LRD1, QRO1, SAT1 |
| INC-260016 | wan-cut | 2026-03-20T07:12 | PHX1 |
| INC-260017 | phish-lockouts | 2026-02-10T06:56 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260018 | tms-ratelimit | 2026-05-02T21:56 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260019 | badge-controller | 2026-09-16T05:41 | GDL1 |
| INC-260020 | printsrv-disk | 2026-04-17T14:12 | ABE1, ONT1, ORD1, SEA1 |
| INC-260021 | wmsdb-failover | 2026-05-01T23:27 | HOU1, IND1, LRD1, ONT1, STL1 |
| INC-260022 | wifi-firmware | 2026-07-05T13:27 | RNO1 |
| INC-260023 | edi-cert | 2026-01-27T06:12 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260024 | mfa-push | 2026-02-27T14:56 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260025 | label-template | 2026-07-15T23:56 | JOL1, MCI1, MTY1, QRO1, SCK1 |
| INC-260026 | wan-cut | 2026-07-23T07:03 | JAX1 |
| INC-260027 | phish-lockouts | 2026-02-17T05:27 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260028 | tms-ratelimit | 2026-11-22T13:56 | DAL0, MTY0, DAL1, FTW1, HOU1, HOU2 … |
| INC-260029 | badge-controller | 2026-03-27T23:41 | QRO1 |
| INC-260030 | printsrv-disk | 2026-03-04T06:03 | JAX1, ONT1, ORD1, PHX1, SAV1, SCK1 |

## Ticket corpus targets
2,000 tickets · priority P1 3%, P2 15%, P3 52%, P4 30% · Spanish ~20% · duplicates of incidents 8% · prompt-injection 3% (Gemini-authored) · PII 40% · authors nemotron 80%, gemini 20%

**As planned (from the seeded users):** P1 3.2%, P2 14.9%, P3 51.9%, P4 29.9% · Spanish 20.1% · duplicates 160 · injections 60 · categories Access & Identity 473, WMS & Business Apps 379, Warehouse Devices 363, Endpoint 258, Network & Wi-Fi 253, Email & Collaboration 184, Security 90
