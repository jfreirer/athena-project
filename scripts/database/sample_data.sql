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

-- Development users. Password for both: athena-dev-password
INSERT INTO core.users (email, full_name, hashed_password, disabled)
VALUES
    (
        'admin@acmesoftware.io',
        'Acme Admin',
        '$argon2id$v=19$m=65536,t=3,p=4$VhZum5zaXZ2kmawSVyttPA$/rn7Myog2DaUqB4e9l4E6mQI8Amh9LjiduKLvbGGt5M',
        false
    ),
    (
        'disabled@acmesoftware.io',
        'Disabled User',
        '$argon2id$v=19$m=65536,t=3,p=4$VhZum5zaXZ2kmawSVyttPA$/rn7Myog2DaUqB4e9l4E6mQI8Amh9LjiduKLvbGGt5M',
        true
    );

-- Memberships. admin@ belongs to two organizations to test multitenancy.
INSERT INTO core.memberships (user_id, organization_id, role)
VALUES
    (
        (SELECT user_id FROM core.users WHERE email = 'admin@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'owner'
    ),
    (
        (SELECT user_id FROM core.users WHERE email = 'admin@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'fintechnexus.com'),
        'admin'
    ),
    (
        (SELECT user_id FROM core.users WHERE email = 'disabled@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'member'
    );
