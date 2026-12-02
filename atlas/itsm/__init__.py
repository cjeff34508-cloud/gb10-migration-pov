"""Mock ITSM (:8704) and approval service (:8705) for Atlas W3 (step 2.3).

Permission tiers: read · write · privileged. Privileged actions (MFA reset, account unlock, group grant) execute
only with a single-use approval token signed by the approval service. Enforcement lives in these servers, never in
the prompt, so text in a ticket or a tool result cannot talk the agent past it (S8, S10).
"""
