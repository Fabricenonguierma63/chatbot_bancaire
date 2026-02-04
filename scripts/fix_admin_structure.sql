-- ============================================================================
-- SCRIPT DE CORRECTION DE LA STRUCTURE ADMIN
-- ============================================================================
-- Ce script corrige les problèmes de structure de la table admin_users
-- Exécutez-le dans pgAdmin ou via psql

-- 1. Supprimer la table admins (doublon inutile)
DROP TABLE IF EXISTS public.admins CASCADE;
DROP SEQUENCE IF EXISTS public.admins_admin_id_seq CASCADE;

-- 2. Corriger la structure de admin_users
-- D'abord, supprimer la table existante
DROP TABLE IF EXISTS public.admin_users CASCADE;
DROP SEQUENCE IF EXISTS public.admin_users_user_id_seq CASCADE;

-- 3. Recréer la table avec la bonne structure
CREATE TABLE public.admin_users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    nom VARCHAR(100),
    prenom VARCHAR(100),
    role VARCHAR(50) NOT NULL DEFAULT 'admin',
    is_active BOOLEAN DEFAULT TRUE,
    date_creation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    derniere_connexion TIMESTAMP,
    date_modification TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,
    CONSTRAINT admin_users_role_check CHECK (role IN ('admin', 'super_admin', 'moderateur'))
);

-- 4. Créer les index pour optimiser les requêtes
CREATE INDEX idx_admin_users_email ON public.admin_users(email);
CREATE INDEX idx_admin_users_username ON public.admin_users(username);
CREATE INDEX idx_admin_users_active ON public.admin_users(is_active);
CREATE INDEX idx_admin_users_role ON public.admin_users(role);

-- 5. Insérer les comptes admin par défaut
-- Note: Ces mots de passe doivent être changés après la première connexion

-- Compte super_admin (admin/Admin123!)
INSERT INTO public.admin_users (
    username, 
    email, 
    password_hash,
    nom,
    prenom, 
    role, 
    is_active
) VALUES (
    'admin',
    'admin@chatbot.local',
    'scrypt:32768:8:1$ZvMCifsCXWFdK90I$e3b5664cf292e9046978cfcd3ead5d03a0a30bdff1e487a1e6ab8418e7629bf4049a91477762688f594f360a418cc779c29bf0fe7b84f8ec827f80e4e5d0f3ac',
    'Administrateur',
    'Système',
    'super_admin',
    TRUE
) ON CONFLICT (username) DO NOTHING;

-- Compte admin secondaire (fabrice123 avec le mot de passe existant)
INSERT INTO public.admin_users (
    username, 
    email, 
    password_hash,
    nom,
    prenom,
    role, 
    is_active
) VALUES (
    'fabrice123',
    'fabrice.nonguierma63@gmail.com',
    'scrypt:32768:8:1$TU49QHeoCazZkH39$c9dc86d8b564447cf15ee2c9e0e738fb7a1dfc134350f7ea4eef70398288b5541ea9d2a9b078b8f272b585f916e68c9d004f3cd30ecdada8eadaed41a3d7df67',
    'Nonguierma',
    'Fabrice',
    'admin',
    TRUE
) ON CONFLICT (username) DO NOTHING;

-- 6. Vérifier les données insérées
SELECT 
    user_id,
    username,
    email,
    nom,
    prenom,
    role,
    is_active,
    date_creation
FROM public.admin_users
ORDER BY user_id;

-- ============================================================================
-- RÉSULTAT ATTENDU
-- ============================================================================
-- user_id | username    | email                          | role        | is_active
-- --------|-------------|--------------------------------|-------------|----------
-- 1       | admin       | admin@chatbot.local            | super_admin | t
-- 2       | fabrice123  | fabrice.nonguierma63@gmail.com | admin       | t
-- ============================================================================

-- INFORMATIONS DE CONNEXION:
-- Username: admin
-- Password: Admin123!
-- 
-- Username: fabrice123  
-- Password: [votre mot de passe existant]
-- ============================================================================