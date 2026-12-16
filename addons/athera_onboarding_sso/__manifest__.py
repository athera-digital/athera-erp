{
    "name": "Athera Onboarding SSO",
    "summary": "Menu that signs an Athera consultant into Athera Onboarding (HMAC token, POST form, 60 s, one use)",
    "version": "20.0.1.0.0",
    "category": "Hidden",
    "author": "PT Athera Digital Solution",
    "website": "https://athera-digital.com",
    "license": "Other proprietary",
    "depends": ["web"],
    "data": [
        "security/athera_onboarding_sso_security.xml",
        "data/ir_config_parameter.xml",
        "views/athera_onboarding_sso_menu.xml",
    ],
    "installable": True,
}
