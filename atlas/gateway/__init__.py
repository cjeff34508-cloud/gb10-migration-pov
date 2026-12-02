"""LLM Gateway (step 2.4): the migration seam. Every model call names its workload; the gateway picks provider and
model (atlas.config), applies the budget cap, maps features to the provider's API, and writes the audit log."""
