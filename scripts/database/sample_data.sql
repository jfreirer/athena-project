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

-- Development users. Password for all of them: dev
-- - superadmin@athena.dev: platform superadmin, no memberships (sees every organization).
-- - admin@acmesoftware.io: admin of Acme and Fintech Nexus.
-- - member@acmesoftware.io: member of Acme.
-- - disabled@acmesoftware.io: member of Acme, cannot log in.
INSERT INTO core.users (email, full_name, hashed_password, disabled, is_superadmin)
VALUES
    (
        'superadmin@athena.dev',
        'Athena Superadmin',
        '$argon2id$v=19$m=65536,t=3,p=4$z3tDtjcL97GbFf5no5Y8yA$3UHUK4N431hmKlt6gknsHJnDBZYv2Rmghn8vyVMRIIE',
        false,
        true
    ),
    (
        'admin@acmesoftware.io',
        'Acme Admin',
        '$argon2id$v=19$m=65536,t=3,p=4$z3tDtjcL97GbFf5no5Y8yA$3UHUK4N431hmKlt6gknsHJnDBZYv2Rmghn8vyVMRIIE',
        false,
        false
    ),
    (
        'member@acmesoftware.io',
        'Acme Member',
        '$argon2id$v=19$m=65536,t=3,p=4$z3tDtjcL97GbFf5no5Y8yA$3UHUK4N431hmKlt6gknsHJnDBZYv2Rmghn8vyVMRIIE',
        false,
        false
    ),
    (
        'disabled@acmesoftware.io',
        'Disabled User',
        '$argon2id$v=19$m=65536,t=3,p=4$z3tDtjcL97GbFf5no5Y8yA$3UHUK4N431hmKlt6gknsHJnDBZYv2Rmghn8vyVMRIIE',
        true,
        false
    );

-- Memberships. admin@ belongs to two organizations to test multitenancy.
INSERT INTO core.memberships (user_id, organization_id, role)
VALUES
    (
        (SELECT user_id FROM core.users WHERE email = 'admin@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'admin'
    ),
    (
        (SELECT user_id FROM core.users WHERE email = 'admin@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'fintechnexus.com'),
        'admin'
    ),
    (
        (SELECT user_id FROM core.users WHERE email = 'member@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'member'
    ),
    (
        (SELECT user_id FROM core.users WHERE email = 'disabled@acmesoftware.io'),
        (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io'),
        'member'
    );

-- Teams of Acme, created by admin@. A team member must be a member of the team's organization.
INSERT INTO core.teams (organization_id, name, description, created_by, updated_by)
SELECT o.organization_id, t.name, t.description, u.user_id, u.user_id
FROM (
    VALUES
        ('Backend', 'APIs, database and integrations'),
        ('Frontend', 'Web application and design system')
) AS t (name, description)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.users u ON u.email = 'admin@acmesoftware.io';

-- Team members, added by admin@: admin@ in both teams, member@ in Frontend, disabled@ only in Backend.
INSERT INTO core.team_members (team_id, user_id, organization_id, added_by)
SELECT t.team_id, u.user_id, t.organization_id, author.user_id
FROM (
    VALUES
        ('Backend', 'admin@acmesoftware.io'),
        ('Backend', 'disabled@acmesoftware.io'),
        ('Frontend', 'admin@acmesoftware.io'),
        ('Frontend', 'member@acmesoftware.io')
) AS m (team_name, email)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.teams t ON t.organization_id = o.organization_id AND t.name = m.team_name
JOIN core.users u ON u.email = m.email
JOIN core.users author ON author.email = 'admin@acmesoftware.io';
