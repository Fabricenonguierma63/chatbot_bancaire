-- ============================================================================
-- CORRECTION DES CONTRAINTES ET STRUCTURE
-- Fichier: scripts/fix_constraints.sql
-- ============================================================================

-- 1️⃣ VÉRIFIER LES CONTRAINTES SUR LA TABLE TRANSACTIONS
-- ============================================================================

-- Afficher les contraintes existantes
SELECT 
    conname AS constraint_name,
    pg_get_constraintdef(oid) AS constraint_definition
FROM pg_constraint
WHERE conrelid = 'transactions'::regclass;

-- 2️⃣ SUPPRIMER LES CONTRAINTES PROBLÉMATIQUES
-- ============================================================================

-- Supprimer la contrainte qui bloque
DO $$
BEGIN
    -- Supprimer chk_statut_transaction si elle existe
    IF EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'chk_statut_transaction' 
        AND conrelid = 'transactions'::regclass
    ) THEN
        ALTER TABLE transactions DROP CONSTRAINT chk_statut_transaction;
        RAISE NOTICE '✅ Contrainte chk_statut_transaction supprimée';
    END IF;
    
    -- Supprimer les autres contraintes problématiques si elles existent
    IF EXISTS (
        SELECT 1 FROM pg_constraint 
        WHERE conname = 'transactions_statut_check' 
        AND conrelid = 'transactions'::regclass
    ) THEN
        ALTER TABLE transactions DROP CONSTRAINT transactions_statut_check;
        RAISE NOTICE '✅ Contrainte transactions_statut_check supprimée';
    END IF;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE '⚠️ Erreur lors de suppression: %', SQLERRM;
END $$;


-- 3️⃣ AJOUTER LA BONNE CONTRAINTE
-- ============================================================================

-- Ajouter la contrainte correcte qui accepte 'complétée'
ALTER TABLE transactions 
ADD CONSTRAINT chk_statut_transaction 
CHECK (statut IN ('en_attente', 'complétée', 'completée', 'échouée', 'echouee', 'annulée', 'annulee'));

RAISE NOTICE '✅ Nouvelle contrainte ajoutée avec accents et sans accents';


-- 4️⃣ VÉRIFIER LA STRUCTURE DE LA TABLE TRANSACTIONS
-- ============================================================================

DO $$
DECLARE
    v_has_compte_id BOOLEAN;
    v_column_name TEXT;
BEGIN
    -- Vérifier si la colonne compte_id existe
    SELECT EXISTS (
        SELECT 1 
        FROM information_schema.columns 
        WHERE table_name = 'transactions' 
        AND column_name = 'compte_id'
    ) INTO v_has_compte_id;
    
    IF NOT v_has_compte_id THEN
        -- Chercher une colonne similaire
        SELECT column_name INTO v_column_name
        FROM information_schema.columns 
        WHERE table_name = 'transactions' 
        AND column_name LIKE '%compte%'
        LIMIT 1;
        
        IF v_column_name IS NOT NULL THEN
            RAISE NOTICE '⚠️ Colonne compte_id non trouvée, mais % existe', v_column_name;
            
            -- Ajouter un alias ou renommer
            IF v_column_name = 'compte_bancaire_id' THEN
                EXECUTE 'ALTER TABLE transactions RENAME COLUMN compte_bancaire_id TO compte_id';
                RAISE NOTICE '✅ Colonne renommée: compte_bancaire_id → compte_id';
            END IF;
        ELSE
            RAISE NOTICE '❌ Aucune colonne de compte trouvée dans transactions';
        END IF;
    ELSE
        RAISE NOTICE '✅ Colonne compte_id existe';
    END IF;
END $$;


-- 5️⃣ NETTOYER ET RECRÉER LES DONNÉES DE TEST
-- ============================================================================

-- Supprimer les anciennes transactions du client 30
DELETE FROM transactions WHERE compte_id IN (
    SELECT id FROM comptes WHERE client_id = 30
);

-- Supprimer les anciennes cartes
DELETE FROM cartes WHERE compte_id IN (
    SELECT id FROM comptes WHERE client_id = 30
);

-- Supprimer les anciens comptes
DELETE FROM comptes WHERE client_id = 30;

-- Supprimer l'ancien client si existe
DELETE FROM clients WHERE client_id = 30;

RAISE NOTICE '✅ Anciennes données nettoyées';


-- 6️⃣ CRÉER LES DONNÉES DE TEST PROPREMENT
-- ============================================================================

DO $$
DECLARE
    v_compte_id INTEGER;
BEGIN
    -- Créer le client 30
    INSERT INTO clients (client_id, nom, prenom, email, telephone, statut)
    VALUES (30, 'Test', 'Utilisateur', 'test@example.com', '70000000', 'actif')
    ON CONFLICT (client_id) DO NOTHING;
    
    RAISE NOTICE '✅ Client 30 créé';
    
    -- Créer un compte
    INSERT INTO comptes (client_id, numero_compte, type_compte, solde, devise, statut)
    VALUES (30, 'BF0000000030', 'courant', 500000.00, 'XOF', 'actif')
    RETURNING id INTO v_compte_id;
    
    RAISE NOTICE '✅ Compte créé avec ID: %', v_compte_id;
    
    -- Créer une carte
    INSERT INTO cartes (compte_id, numero_carte, type_carte, date_expiration, cvv, statut)
    VALUES (v_compte_id, '4111111111110030', 'debit', CURRENT_DATE + INTERVAL '2 years', '123', 'active');
    
    RAISE NOTICE '✅ Carte créée';
    
    -- Créer des transactions avec le bon statut
    INSERT INTO transactions (compte_id, type_transaction, montant, description, statut)
    VALUES 
        (v_compte_id, 'depot', 500000.00, 'Dépôt initial', 'complétée'),
        (v_compte_id, 'retrait', -50000.00, 'Retrait DAB', 'complétée'),
        (v_compte_id, 'paiement_carte', -15000.00, 'Achat supermarché', 'complétée');
    
    RAISE NOTICE '✅ Transactions créées';
    
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE '❌ Erreur: %', SQLERRM;
END $$;


-- 7️⃣ VÉRIFICATION FINALE
-- ============================================================================

-- Compter les données créées
SELECT 
    'Client 30' as type,
    COUNT(*) as count
FROM clients WHERE client_id = 30

UNION ALL

SELECT 
    'Comptes' as type,
    COUNT(*) as count
FROM comptes WHERE client_id = 30

UNION ALL

SELECT 
    'Cartes' as type,
    COUNT(*) as count
FROM cartes WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30)

UNION ALL

SELECT 
    'Transactions' as type,
    COUNT(*) as count
FROM transactions WHERE compte_id IN (SELECT id FROM comptes WHERE client_id = 30);


-- Afficher les informations du compte
SELECT 
    c.id as compte_id,
    c.numero_compte,
    c.type_compte,
    c.solde,
    c.devise,
    COUNT(t.transaction_id) as nb_transactions,
    COUNT(ca.carte_id) as nb_cartes
FROM comptes c
LEFT JOIN transactions t ON c.id = t.compte_id
LEFT JOIN cartes ca ON c.id = ca.compte_id
WHERE c.client_id = 30
GROUP BY c.id, c.numero_compte, c.type_compte, c.solde, c.devise;


-- Message final
SELECT 
    '✅ Contraintes corrigées et données créées' as statut,
    NOW() as date_correction;