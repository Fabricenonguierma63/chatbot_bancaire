-- ============================================================
-- Script de création du système d'authentification
-- ============================================================

-- 1. Création de la table des utilisateurs (clients avec authentification)
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    client_id INTEGER UNIQUE REFERENCES clients(client_id) ON DELETE CASCADE,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    email VARCHAR(150) UNIQUE NOT NULL,
    role VARCHAR(20) DEFAULT 'client' CHECK (role IN ('client', 'admin', 'support')),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    last_login TIMESTAMP,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Index pour améliorer les performances
CREATE INDEX IF NOT EXISTS idx_users_username ON users(username);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);
CREATE INDEX IF NOT EXISTS idx_users_client ON users(client_id);
CREATE INDEX IF NOT EXISTS idx_users_role ON users(role);

-- 3. Table pour les tokens de session
CREATE TABLE IF NOT EXISTS auth_tokens (
    token_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    token VARCHAR(255) UNIQUE NOT NULL,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ip_address INET,
    user_agent TEXT
);

CREATE INDEX IF NOT EXISTS idx_auth_tokens_token ON auth_tokens(token);
CREATE INDEX IF NOT EXISTS idx_auth_tokens_user ON auth_tokens(user_id);
CREATE INDEX IF NOT EXISTS idx_auth_tokens_expires ON auth_tokens(expires_at);

-- 4. Table pour les tentatives de connexion (audit de sécurité)
CREATE TABLE IF NOT EXISTS login_attempts (
    attempt_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    ip_address INET,
    user_agent TEXT,
    success BOOLEAN NOT NULL,
    failure_reason VARCHAR(100),
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_login_attempts_username ON login_attempts(username, attempted_at);
CREATE INDEX IF NOT EXISTS idx_login_attempts_ip ON login_attempts(ip_address, attempted_at);

-- 5. Fonction pour nettoyer les tokens expirés
CREATE OR REPLACE FUNCTION clean_expired_tokens()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    deleted_count INTEGER;
BEGIN
    DELETE FROM auth_tokens
    WHERE expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS deleted_count = ROW_COUNT;
    RETURN deleted_count;
END;
$$;

-- 6. Fonction pour mettre à jour updated_at automatiquement
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$;

-- 7. Trigger pour updated_at sur users
DROP TRIGGER IF EXISTS trigger_users_updated_at ON users;
CREATE TRIGGER trigger_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- 8. Fonction pour gérer les tentatives de connexion échouées
CREATE OR REPLACE FUNCTION handle_failed_login(p_username VARCHAR)
RETURNS VOID
LANGUAGE plpgsql
AS $$
DECLARE
    v_user_id INTEGER;
    v_attempts INTEGER;
BEGIN
    SELECT user_id, failed_login_attempts INTO v_user_id, v_attempts
    FROM users
    WHERE username = p_username;
    
    IF v_user_id IS NOT NULL THEN
        v_attempts := v_attempts + 1;
        
        IF v_attempts >= 5 THEN
            UPDATE users
            SET 
                failed_login_attempts = v_attempts,
                locked_until = CURRENT_TIMESTAMP + INTERVAL '30 minutes'
            WHERE user_id = v_user_id;
        ELSE
            UPDATE users
            SET failed_login_attempts = v_attempts
            WHERE user_id = v_user_id;
        END IF;
    END IF;
END;
$$;

-- 9. Fonction pour réinitialiser les tentatives de connexion
CREATE OR REPLACE FUNCTION reset_failed_login(p_user_id INTEGER)
RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE users
    SET 
        failed_login_attempts = 0,
        locked_until = NULL,
        last_login = CURRENT_TIMESTAMP
    WHERE user_id = p_user_id;
END;
$$;

-- 10. Vue pour les statistiques d'authentification
CREATE OR REPLACE VIEW v_auth_stats AS
SELECT 
    DATE(attempted_at) as date,
    COUNT(*) as total_attempts,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful_logins,
    SUM(CASE WHEN NOT success THEN 1 ELSE 0 END) as failed_logins,
    COUNT(DISTINCT username) as unique_users,
    COUNT(DISTINCT ip_address) as unique_ips
FROM login_attempts
GROUP BY DATE(attempted_at)
ORDER BY date DESC;

-- 11. Vue pour les utilisateurs actifs
CREATE OR REPLACE VIEW v_active_users AS
SELECT 
    u.user_id,
    u.username,
    u.email,
    u.role,
    u.last_login,
    c.nom,
    c.prenom,
    COUNT(DISTINCT s.session_id) as total_sessions
FROM users u
LEFT JOIN clients c ON u.client_id = c.client_id
LEFT JOIN sessions_conversation s ON c.client_id = s.client_id
WHERE u.is_active = TRUE
GROUP BY u.user_id, u.username, u.email, u.role, u.last_login, c.nom, c.prenom
ORDER BY u.last_login DESC NULLS LAST;

-- 12. Commentaires sur les tables
COMMENT ON TABLE users IS 'Table des utilisateurs avec authentification';
COMMENT ON TABLE auth_tokens IS 'Tokens de session pour l''authentification';
COMMENT ON TABLE login_attempts IS 'Historique des tentatives de connexion';
COMMENT ON COLUMN users.password_hash IS 'Hash bcrypt du mot de passe';
COMMENT ON COLUMN users.failed_login_attempts IS 'Nombre de tentatives de connexion échouées';
COMMENT ON COLUMN users.locked_until IS 'Date jusqu''à laquelle le compte est bloqué';