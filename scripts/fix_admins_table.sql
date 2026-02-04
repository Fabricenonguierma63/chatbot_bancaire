-- Script pour créer la table admins manquante
-- À exécuter dans PostgreSQL

-- Créer la table admins si elle n'existe pas
CREATE TABLE IF NOT EXISTS admins (
    admin_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'admin' CHECK (role IN ('admin', 'super_admin', 'moderateur')),
    active BOOLEAN DEFAULT TRUE,
    date_creation TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    derniere_connexion TIMESTAMP,
    created_by INTEGER REFERENCES admins(admin_id),
    CONSTRAINT valid_email CHECK (email ~* '^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$')
);

-- Index pour optimiser les recherches
CREATE INDEX IF NOT EXISTS idx_admins_username ON admins(username);
CREATE INDEX IF NOT EXISTS idx_admins_email ON admins(email);
CREATE INDEX IF NOT EXISTS idx_admins_active ON admins(active);

-- Commentaires
COMMENT ON TABLE admins IS 'Table des administrateurs du système';
COMMENT ON COLUMN admins.admin_id IS 'Identifiant unique de l''administrateur';
COMMENT ON COLUMN admins.username IS 'Nom d''utilisateur pour la connexion';
COMMENT ON COLUMN admins.role IS 'Rôle de l''administrateur (admin, super_admin, moderateur)';
COMMENT ON COLUMN admins.active IS 'Indique si le compte admin est actif';

-- Afficher le résultat
SELECT 'Table admins créée avec succès!' as message;