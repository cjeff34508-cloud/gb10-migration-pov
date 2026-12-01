<!-- SYNTHETIC · author: nemotron-3.5-lightning · pilot 2026-12-01 · topic: Privileged access request procedure -->
# Privileged Access Request Procedure

**Audience:** Security

**Last reviewed:** 2026-03-15

Halcyon Freight operates under a strict Zero Trust framework. All privileged access to core logistics platforms, ERP systems, and network infrastructure must be requested, approved, and audited through this formal procedure. Unauthorized elevation of privileges is a violation of the Acceptable Use Policy and may result in disciplinary action.

### Purpose
To ensure that all privileged access is granted on a just-in-time (JIT) basis, with minimal privilege, and with full auditability. This procedure applies to all Halcyon Freight employees, contractors, and third-party vendors requiring elevated permissions.

### Scope
This procedure covers root access, administrator accounts, service accounts, and any account capable of modifying system configurations or accessing sensitive data within Halcyon Freight’s IT environment.

### Procedure

1.  **Submit Request:** The requester must submit a Privileged Access Request (PAR) form via the Halcyon Freight ServiceNow portal. The form must include the specific system, the required privilege level, the business justification, and the anticipated duration of access.
2.  **Manager Approval:** The requester’s direct manager must review and approve the request, confirming the business need and allocating budget for the access cost if applicable.
3.  **Security Review:** The Information Security team evaluates the request against the principle of least privilege. They verify the requester’s role and ensure the access does not conflict with existing permissions or compliance requirements (e.g., SOC2, ISO 27001).
4.  **Approval Workflow:** Upon successful Security review, the request enters the approval queue. The CISO or designated delegate provides final authorization.
5.  **Provisioning:** Approved requests are provisioned by the Systems Administration team. Access is typically granted via a Just-In-Time (JIT) vaulting solution (e.g., CyberArk or similar) rather than static credentials.
6.  **Notification:** The requester and their manager receive automated notification upon provisioning. A temporary, time-bounded credential is generated.
7.  **Usage and Monitoring:** All privileged sessions are recorded. The requester must adhere to the Halcyon Freight Acceptable Use Policy. Any anomalous activity triggers an immediate alert to the Security Operations Center (SOC).
8.  **Expiration and Revocation:** Access expires automatically at the end of the approved duration. If the duration needs extension, a new PAR must be submitted. Requesters may not extend access independently.

### Policy Reference
Requests must comply with **Halcyon Freight Policy HR-SEC-2024-08**, "Privileged Access Management." For immediate assistance or to report a policy violation, contact the Security Operations desk at **extension 4410**.

### Post-Approval Review
All privileged access grants are reviewed quarterly by the Security Committee to identify trends, verify compliance, and update access matrices.