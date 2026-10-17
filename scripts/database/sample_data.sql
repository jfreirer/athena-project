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

-- Projects of Acme, created by admin@.
INSERT INTO core.projects (organization_id, key, name, description, created_by, updated_by)
SELECT o.organization_id, p.key, p.name, p.description, u.user_id, u.user_id
FROM (
    VALUES
        ('ATH', 'Athena Platform', 'Core platform: organizations, projects and tasks'),
        ('WEB', 'Corporate Website', 'Public website and landing pages')
) AS p (key, name, description)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.users u ON u.email = 'admin@acmesoftware.io';

-- Project members, added by admin@: admin@ manages both projects, member@ works on ATH
-- and only reads WEB, disabled@ only in ATH. A project member must be a member of the project's organization.
INSERT INTO core.project_members (project_id, user_id, organization_id, role, added_by)
SELECT p.project_id, u.user_id, p.organization_id, m.role, author.user_id
FROM (
    VALUES
        ('ATH', 'admin@acmesoftware.io', 'admin'),
        ('ATH', 'member@acmesoftware.io', 'member'),
        ('ATH', 'disabled@acmesoftware.io', 'member'),
        ('WEB', 'admin@acmesoftware.io', 'admin'),
        ('WEB', 'member@acmesoftware.io', 'viewer')
) AS m (project_key, email, role)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = m.project_key
JOIN core.users u ON u.email = m.email
JOIN core.users author ON author.email = 'admin@acmesoftware.io';

-- Workflows. ATH uses the default one (every transition allowed, as the API creates it).
-- WEB has its own statuses and a linear flow (with a way back from review).
INSERT INTO core.workflow_statuses (organization_id, project_id, name, category, position, is_initial)
SELECT p.organization_id, p.project_id, s.name, s.category, s.position, s.position = 0
FROM (
    VALUES
        ('ATH', 'Por hacer', 'todo', 0),
        ('ATH', 'En curso', 'in_progress', 1),
        ('ATH', 'En revisión', 'in_progress', 2),
        ('ATH', 'Hecho', 'done', 3),
        ('WEB', 'Pendiente', 'todo', 0),
        ('WEB', 'En diseño', 'in_progress', 1),
        ('WEB', 'En desarrollo', 'in_progress', 2),
        ('WEB', 'Publicado', 'done', 3)
) AS s (project_key, name, category, position)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = s.project_key;

-- ATH: every status to every other one
INSERT INTO core.workflow_transitions (organization_id, project_id, from_status_id, to_status_id)
SELECT a.organization_id, a.project_id, a.status_id, b.status_id
FROM core.workflow_statuses a
JOIN core.workflow_statuses b ON b.project_id = a.project_id AND b.status_id <> a.status_id
JOIN core.projects p ON p.project_id = a.project_id AND p.key = 'ATH'
JOIN core.organizations o ON o.organization_id = p.organization_id AND o.domain = 'acmesoftware.io';

-- WEB: Pendiente -> En diseño -> En desarrollo -> Publicado, and En desarrollo -> En diseño
INSERT INTO core.workflow_transitions (organization_id, project_id, from_status_id, to_status_id)
SELECT p.organization_id, p.project_id, a.status_id, b.status_id
FROM (
    VALUES
        ('Pendiente', 'En diseño'),
        ('En diseño', 'En desarrollo'),
        ('En desarrollo', 'En diseño'),
        ('En desarrollo', 'Publicado')
) AS t (from_name, to_name)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'WEB'
JOIN core.workflow_statuses a ON a.project_id = p.project_id AND a.name = t.from_name
JOIN core.workflow_statuses b ON b.project_id = p.project_id AND b.name = t.to_name;

-- Work items of ATH, reported by admin@: two epics, their tasks, a bug and some subtasks.
-- Numbers are explicit here; the API takes them from projects.task_counter (updated at the end).
-- Epics, tasks and bugs first (they are linked to their epics afterwards)
INSERT INTO core.tasks (
    organization_id, project_id, number, type, parent_id, title, status_id, priority,
    assignee_id, created_by, updated_by
)
SELECT p.organization_id, p.project_id, t.number, t.type, NULL, t.title, ws.status_id, t.priority,
    assignee.user_id, author.user_id, author.user_id
FROM (
    VALUES
        (1, 'epic', 'Project management', 'En curso', 'high', 'admin@acmesoftware.io'),
        (2, 'task', 'Projects and project members', 'Hecho', 'high', 'admin@acmesoftware.io'),
        (3, 'task', 'Epics, tasks and subtasks', 'En curso', 'high', 'member@acmesoftware.io'),
        (6, 'epic', 'Documentation', 'Por hacer', 'medium', NULL),
        (7, 'task', 'Upload documents', 'Por hacer', 'low', NULL),
        (8, 'bug', 'Login redirects to a blank page', 'En revisión', 'urgent', 'admin@acmesoftware.io')
) AS t (number, type, title, status_name, priority, assignee_email)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'ATH'
JOIN core.workflow_statuses ws ON ws.project_id = p.project_id AND ws.name = t.status_name
JOIN core.users author ON author.email = 'admin@acmesoftware.io'
LEFT JOIN core.users assignee ON assignee.email = t.assignee_email;

-- Subtasks of ATH-3 (a subtask is always created with its parent)
INSERT INTO core.tasks (
    organization_id, project_id, number, type, parent_id, title, status_id, priority,
    assignee_id, created_by, updated_by
)
SELECT p.organization_id, p.project_id, s.number, 'subtask', parent.task_id, s.title, ws.status_id,
    'medium', assignee.user_id, author.user_id, author.user_id
FROM (
    VALUES
        (4, 3, 'Task numbering per project', 'Hecho'),
        (5, 3, 'Task screens', 'Por hacer')
) AS s (number, parent_number, title, status_name)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'ATH'
JOIN core.workflow_statuses ws ON ws.project_id = p.project_id AND ws.name = s.status_name
JOIN core.tasks parent ON parent.project_id = p.project_id AND parent.number = s.parent_number
JOIN core.users author ON author.email = 'admin@acmesoftware.io'
JOIN core.users assignee ON assignee.email = 'member@acmesoftware.io';

-- Details of the bug ATH-8
INSERT INTO core.bug_details (task_id, organization_id, severity, steps_to_reproduce, environment, affected_version)
SELECT t.task_id, t.organization_id, 'critical',
    E'1. Log out\n2. Open a project URL directly\n3. Log in\n\nExpected: the project opens.\nActual: a blank page.',
    'Safari 18 / macOS 15, producción', '0.3.0'
FROM core.tasks t
JOIN core.projects p ON p.project_id = t.project_id AND p.key = 'ATH'
JOIN core.organizations o ON o.organization_id = p.organization_id AND o.domain = 'acmesoftware.io'
WHERE t.number = 8;

-- Tasks inside their epics: ATH-2 and ATH-3 in ATH-1, ATH-7 in ATH-6. ATH-8 has no epic.
UPDATE core.tasks t
SET parent_id = epic.task_id
FROM (VALUES (2, 1), (3, 1), (7, 6)) AS link (number, epic_number),
    core.projects p,
    core.tasks epic
WHERE p.key = 'ATH'
    AND p.organization_id = (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io')
    AND t.project_id = p.project_id AND t.number = link.number
    AND epic.project_id = p.project_id AND epic.number = link.epic_number;

UPDATE core.projects p
SET task_counter = (SELECT max(number) FROM core.tasks t WHERE t.project_id = p.project_id)
WHERE EXISTS (SELECT 1 FROM core.tasks t WHERE t.project_id = p.project_id);

-- Estimates of the tasks and bugs of ATH (minutes)
UPDATE core.tasks t
SET estimate_minutes = e.minutes
FROM (VALUES (2, 960), (3, 1440), (7, 480), (8, 240)) AS e (number, minutes),
    core.projects p
WHERE p.key = 'ATH'
    AND p.organization_id = (SELECT organization_id FROM core.organizations WHERE domain = 'acmesoftware.io')
    AND t.project_id = p.project_id AND t.number = e.number;

-- Time logged on ATH over the last weeks (relative to today, so the report always has data)
INSERT INTO core.time_entries (
    organization_id, project_id, task_id, task_type, user_id, work_date, minutes, comment, created_by
)
SELECT t.organization_id, t.project_id, t.task_id, t.type, u.user_id,
    CURRENT_DATE - e.days_ago, e.minutes, e.comment, u.user_id
FROM (
    VALUES
        (2, 'admin@acmesoftware.io', 27, 240, 'Modelo de proyectos y miembros'),
        (2, 'admin@acmesoftware.io', 26, 300, 'API y tests'),
        (2, 'admin@acmesoftware.io', 23, 420, 'Pantallas de proyectos'),
        (3, 'member@acmesoftware.io', 20, 360, 'Modelo de tareas'),
        (4, 'member@acmesoftware.io', 19, 180, 'Contador atómico por proyecto'),
        (3, 'member@acmesoftware.io', 13, 300, 'Backlog'),
        (5, 'member@acmesoftware.io', 12, 240, 'Tablero'),
        (5, 'member@acmesoftware.io', 6, 210, 'Detalle de tarea'),
        (8, 'admin@acmesoftware.io', 5, 90, 'Reproducido en Safari'),
        (8, 'admin@acmesoftware.io', 2, 150, 'Corrección de la redirección'),
        (7, 'member@acmesoftware.io', 1, 60, NULL)
) AS e (number, email, days_ago, minutes, comment)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'ATH'
JOIN core.tasks t ON t.project_id = p.project_id AND t.number = e.number
JOIN core.users u ON u.email = e.email;

-- History: every ATH item was created by admin@ (dated with its first activity)
INSERT INTO core.task_events (organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT t.organization_id, t.project_id, t.task_id, u.user_id, 'created',
    jsonb_build_object('type', t.type, 'title', t.title),
    CURRENT_TIMESTAMP - INTERVAL '28 days' + t.number * INTERVAL '1 hour'
FROM core.tasks t
JOIN core.projects p ON p.project_id = t.project_id AND p.key = 'ATH'
JOIN core.organizations o ON o.organization_id = p.organization_id AND o.domain = 'acmesoftware.io'
JOIN core.users u ON u.email = 'admin@acmesoftware.io';

-- A few status changes of ATH-2 and ATH-8 (snapshots of the status as it read then)
INSERT INTO core.task_events (organization_id, project_id, task_id, actor_id, kind, data, created_at)
SELECT t.organization_id, t.project_id, t.task_id, u.user_id, 'field_changed',
    jsonb_build_object(
        'field', 'status',
        'from', jsonb_build_object('status_id', sf.status_id, 'name', sf.name, 'category', sf.category),
        'to', jsonb_build_object('status_id', st.status_id, 'name', st.name, 'category', st.category)
    ),
    CURRENT_TIMESTAMP - e.days_ago * INTERVAL '1 day'
FROM (
    VALUES
        (2, 'admin@acmesoftware.io', 'Por hacer', 'En curso', 26),
        (2, 'admin@acmesoftware.io', 'En curso', 'Hecho', 22),
        (8, 'admin@acmesoftware.io', 'Por hacer', 'En curso', 5),
        (8, 'admin@acmesoftware.io', 'En curso', 'En revisión', 2)
) AS e (number, email, from_name, to_name, days_ago)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'ATH'
JOIN core.tasks t ON t.project_id = p.project_id AND t.number = e.number
JOIN core.workflow_statuses sf ON sf.project_id = p.project_id AND sf.name = e.from_name
JOIN core.workflow_statuses st ON st.project_id = p.project_id AND st.name = e.to_name
JOIN core.users u ON u.email = e.email;

-- Comments on ATH items and on the project itself (number NULL)
INSERT INTO core.comments (organization_id, project_id, task_id, author_id, body, created_at)
SELECT p.organization_id, p.project_id, t.task_id, u.user_id, c.body,
    CURRENT_TIMESTAMP - c.days_ago * INTERVAL '1 day'
FROM (
    VALUES
        (3, 'admin@acmesoftware.io', 'He dejado el modelo de tareas listo. ¿Puedes revisar la numeración por proyecto?', 20),
        (3, 'member@acmesoftware.io', E'Revisado. El contador atómico funciona bien en concurrencia.\nSeguimos con el backlog.', 19),
        (8, 'member@acmesoftware.io', 'Me pasa también en Firefox, no solo en Safari.', 4),
        (8, 'admin@acmesoftware.io', 'Corregido en la rama de login. Pendiente de revisión.', 2),
        (NULL, 'admin@acmesoftware.io', 'Objetivo del trimestre: cerrar la gestión de proyectos y empezar con la documentación.', 25)
) AS c (number, email, body, days_ago)
JOIN core.organizations o ON o.domain = 'acmesoftware.io'
JOIN core.projects p ON p.organization_id = o.organization_id AND p.key = 'ATH'
LEFT JOIN core.tasks t ON t.project_id = p.project_id AND t.number = c.number
JOIN core.users u ON u.email = c.email;
