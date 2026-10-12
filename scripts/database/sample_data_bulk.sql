-- Bulk development data: up to 10 organizations with 20 generated users each.
--
-- Run after sample_data.sql (or on any database with the core schema). Idempotent:
-- running it again inserts nothing new (ON CONFLICT DO NOTHING everywhere).
--
-- - Adds 7 organizations; with the 3 of sample_data.sql that makes 10.
-- - For EVERY organization in core.organizations, creates 20 users
--   (first.last@<organization domain>) and their memberships.
-- - Roles are random, but each organization gets at least one owner, admin,
--   member and guest among its generated users. The rest follow roughly:
--   owner 5%, admin 15%, member 55%, guest 25%.
-- - Password for every generated user: athena-dev-password

BEGIN;

INSERT INTO core.organizations (name, domain)
VALUES
    ('Nimbus Cloud Systems', 'nimbuscloud.io'),
    ('Verde Logistics', 'verdelogistics.com'),
    ('Helix Biotech', 'helixbiotech.com'),
    ('Orbital Media Group', 'orbitalmedia.net'),
    ('Atlas Retail Co.', 'atlasretail.co'),
    ('Quantum Edu Labs', 'quantumedu.org'),
    ('Northwind Energy', 'northwindenergy.com')
ON CONFLICT (domain) DO NOTHING;

-- 20 people per organization. The first name is unique within the organization,
-- so emails never collide. The last name is shifted by a hash of the domain
-- (stable across runs, so a re-run produces the same emails).
CREATE TEMP TABLE seed_people ON COMMIT DROP AS
WITH first_names (first_name, n) AS (
    SELECT * FROM unnest(ARRAY[
        'Lucia', 'Mateo', 'Sofia', 'Hugo', 'Martina', 'Leo', 'Valeria', 'Daniel', 'Paula', 'Pablo',
        'Elena', 'Alvaro', 'Carmen', 'Diego', 'Julia', 'Marco', 'Noa', 'Adrian', 'Irene', 'Bruno'
    ]) WITH ORDINALITY
),
last_names (last_name, n) AS (
    SELECT * FROM unnest(ARRAY[
        'Garcia', 'Martinez', 'Lopez', 'Sanchez', 'Perez', 'Gomez', 'Martin', 'Jimenez', 'Ruiz', 'Hernandez',
        'Diaz', 'Moreno', 'Alvarez', 'Romero', 'Navarro', 'Torres', 'Dominguez', 'Vazquez', 'Ramos', 'Castro'
    ]) WITH ORDINALITY
),
organizations AS (
    SELECT
        organization_id,
        -- Fallback for organizations without a domain
        coalesce(domain, lower(regexp_replace(name, '[^a-zA-Z0-9]+', '', 'g')) || '.example.com') AS email_domain
    FROM core.organizations
)
SELECT
    o.organization_id,
    f.first_name || ' ' || l.last_name AS full_name,
    lower(f.first_name || '.' || l.last_name || '@' || o.email_domain) AS email
FROM organizations o
CROSS JOIN first_names f
JOIN last_names l ON l.n = (f.n + abs(hashtext(o.email_domain))) % 20 + 1;

INSERT INTO core.users (email, full_name, hashed_password)
SELECT
    email,
    full_name,
    -- athena-dev-password (same hash as sample_data.sql)
    '$argon2id$v=19$m=65536,t=3,p=4$VhZum5zaXZ2kmawSVyttPA$/rn7Myog2DaUqB4e9l4E6mQI8Amh9LjiduKLvbGGt5M'
FROM seed_people
ON CONFLICT (email) DO NOTHING;

-- Random roles. The first 4 people of each organization (in random order) get
-- one role each, so every role is present; the rest get a weighted random role.
INSERT INTO core.memberships (user_id, organization_id, role)
SELECT
    user_id,
    organization_id,
    CASE position
        WHEN 1 THEN 'owner'
        WHEN 2 THEN 'admin'
        WHEN 3 THEN 'member'
        WHEN 4 THEN 'guest'
        ELSE CASE
            WHEN dice < 0.05 THEN 'owner'
            WHEN dice < 0.20 THEN 'admin'
            WHEN dice < 0.75 THEN 'member'
            ELSE 'guest'
        END
    END
FROM (
    SELECT
        u.user_id,
        p.organization_id,
        row_number() OVER (PARTITION BY p.organization_id ORDER BY random()) AS position,
        random() AS dice
    FROM seed_people p
    JOIN core.users u ON u.email = p.email
) AS shuffled
ON CONFLICT ON CONSTRAINT uq_memberships_user_organization DO NOTHING;

COMMIT;
