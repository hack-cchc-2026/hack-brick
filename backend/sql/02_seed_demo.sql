-- Deterministic, fictional demo data only. Demo password for every account:
-- BrickIA-Demo-2026!
-- The password is hashed by PostgreSQL's pgcrypto (bcrypt/Blowfish).

INSERT INTO usuarios (id, email, password_hash, nombre, rol, especialidad, telegram_chat_id)
VALUES
    ('10000000-0000-4000-8000-000000000001', 'admin@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Admin Demo', 'administrador', NULL, NULL),
    ('10000000-0000-4000-8000-000000000002', 'inspector@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Inspector Demo', 'inspector', NULL, NULL),
    ('10000000-0000-4000-8000-000000000003', 'postventa@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Postventa Demo', 'postventa', NULL, NULL),
    ('10000000-0000-4000-8000-000000000004', 'pintura@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Cuadrilla Pintura Demo', 'subcontratista', 'pintura', 'demo-chat-pintura'),
    ('10000000-0000-4000-8000-000000000005', 'cerrajeria@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Cuadrilla Cerrajeria Demo', 'subcontratista', 'cerrajeria', 'demo-chat-cerrajeria'),
    ('10000000-0000-4000-8000-000000000006', 'instalaciones@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Cuadrilla Instalaciones Demo', 'subcontratista', 'instalaciones', 'demo-chat-instalaciones'),
    ('10000000-0000-4000-8000-000000000007', 'terminaciones@brickia.demo', crypt('BrickIA-Demo-2026!', gen_salt('bf', 12)), 'Cuadrilla Terminaciones Demo', 'subcontratista', 'terminaciones', 'demo-chat-terminaciones')
ON CONFLICT (id) DO UPDATE SET
    email = EXCLUDED.email,
    password_hash = EXCLUDED.password_hash,
    nombre = EXCLUDED.nombre,
    rol = EXCLUDED.rol,
    especialidad = EXCLUDED.especialidad,
    telegram_chat_id = EXCLUDED.telegram_chat_id,
    activo = TRUE;

INSERT INTO edificios (id, nombre, direccion)
VALUES ('20000000-0000-4000-8000-000000000001', 'Edificio Demo Sur', 'Direccion ficticia, Santiago')
ON CONFLICT (id) DO UPDATE SET nombre = EXCLUDED.nombre, direccion = EXCLUDED.direccion;

INSERT INTO pisos (id, edificio_id, nombre, numero)
VALUES ('30000000-0000-4000-8000-000000000001', '20000000-0000-4000-8000-000000000001', 'Piso 4', 4)
ON CONFLICT (id) DO UPDATE SET edificio_id = EXCLUDED.edificio_id, nombre = EXCLUDED.nombre, numero = EXCLUDED.numero;

INSERT INTO departamentos (id, piso_id, nombre)
VALUES
    ('40000000-0000-4000-8000-000000000001', '30000000-0000-4000-8000-000000000001', 'Depto 401'),
    ('40000000-0000-4000-8000-000000000002', '30000000-0000-4000-8000-000000000001', 'Depto 402')
ON CONFLICT (id) DO UPDATE SET piso_id = EXCLUDED.piso_id, nombre = EXCLUDED.nombre;

INSERT INTO recintos (id, departamento_id, nombre, plano_x, plano_y, plano_w, plano_h)
VALUES
    ('50000000-0000-4000-8000-000000000001', '40000000-0000-4000-8000-000000000001', 'Living', 0.05, 0.05, 0.55, 0.38),
    ('50000000-0000-4000-8000-000000000002', '40000000-0000-4000-8000-000000000001', 'Cocina', 0.62, 0.05, 0.32, 0.28),
    ('50000000-0000-4000-8000-000000000003', '40000000-0000-4000-8000-000000000001', 'Baño Principal', 0.62, 0.38, 0.32, 0.20),
    ('50000000-0000-4000-8000-000000000004', '40000000-0000-4000-8000-000000000001', 'Dormitorio 1', 0.05, 0.50, 0.40, 0.40),
    ('50000000-0000-4000-8000-000000000005', '40000000-0000-4000-8000-000000000001', 'Terraza', 0.52, 0.66, 0.42, 0.24),
    ('50000000-0000-4000-8000-000000000006', '40000000-0000-4000-8000-000000000002', 'Living', 0.05, 0.05, 0.55, 0.38),
    ('50000000-0000-4000-8000-000000000007', '40000000-0000-4000-8000-000000000002', 'Cocina', 0.62, 0.05, 0.32, 0.28),
    ('50000000-0000-4000-8000-000000000008', '40000000-0000-4000-8000-000000000002', 'Baño Principal', 0.62, 0.38, 0.32, 0.20),
    ('50000000-0000-4000-8000-000000000009', '40000000-0000-4000-8000-000000000002', 'Dormitorio 1', 0.05, 0.50, 0.40, 0.40)
ON CONFLICT (id) DO UPDATE SET
    departamento_id = EXCLUDED.departamento_id,
    nombre = EXCLUDED.nombre,
    plano_x = EXCLUDED.plano_x,
    plano_y = EXCLUDED.plano_y,
    plano_w = EXCLUDED.plano_w,
    plano_h = EXCLUDED.plano_h;
