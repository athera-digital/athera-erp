def migrate(cr, version):
    # Leads made by the intake before the flag existed are named "Website: <company>".
    cr.execute("UPDATE crm_lead SET athera_intake = TRUE WHERE name LIKE 'Website: %%'")
