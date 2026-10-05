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

-- Development users. Password for both: athena-dev-password  (DO NOT use in production)
INSERT INTO core.users (organization_id, email, full_name, hashed_password, disabled)
VALUES
    (
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'admin@acmesoftware.io',
        'Acme Admin',
        '$argon2id$v=19$m=65536,t=3,p=4$VhZum5zaXZ2kmawSVyttPA$/rn7Myog2DaUqB4e9l4E6mQI8Amh9LjiduKLvbGGt5M',
        false
    ),
    (
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'disabled@acmesoftware.io',
        'Disabled User',
        '$argon2id$v=19$m=65536,t=3,p=4$VhZum5zaXZ2kmawSVyttPA$/rn7Myog2DaUqB4e9l4E6mQI8Amh9LjiduKLvbGGt5M',
        true
    );
