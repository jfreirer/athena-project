INSERT INTO core.organizations (organization_id, name, domain, created_at, updated_at)
VALUES
    (
        uuidv7(),
        'Acme Software Solutions',
        'acmesoftware.io',
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    ),
    (
        uuidv7(),
        'Fintech Nexus Ltd.',
        'fintechnexus.com',
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    ),
    (
        uuidv7(),
        'CyberPulse Health',
        'cyberpulse.health',
        CURRENT_TIMESTAMP,
        CURRENT_TIMESTAMP
    );
