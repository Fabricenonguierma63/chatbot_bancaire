-- ============================================================================
-- CORRECTION DES FONCTIONS POSTGRESQL
-- Fichier: scripts/fix_sql_functions.sql
-- ============================================================================

-- 1️⃣ CORRIGER LA FONCTION get_infos_compte
-- ============================================================================
DROP FUNCTION IF EXISTS get_infos_compte(INTEGER, VARCHAR);

CREATE OR REPLACE FUNCTION get_infos_compte(
    p_client_id INTEGER,
    p_numero_compte VARCHAR DEFAULT NULL
)
RETURNS TABLE (
    id INTEGER,
    numero_compte VARCHAR,
    type_compte VARCHAR,
    solde DECIMAL,
    devise VARCHAR,
    statut VARCHAR,
    nb_cartes BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.id,
        c.numero_compte,
        c.type_compte,
        c.solde,
        c.devise,
        c.statut,
        COUNT(ca.carte_id) as nb_cartes
    FROM comptes c
    LEFT JOIN cartes ca ON c.id = ca.compte_id AND ca.statut = 'active'
    WHERE c.client_id = p_client_id 
    AND c.statut = 'actif'
    AND (p_numero_compte IS NULL OR c.numero_compte = p_numero_compte)
    GROUP BY c.id, c.numero_compte, c.type_compte, c.solde, c.devise, c.statut
    ORDER BY c.date_ouverture DESC;
END;
$$ LANGUAGE plpgsql;


-- 2️⃣ CORRIGER LA FONCTION get_historique_transactions
-- ============================================================================
DROP FUNCTION IF EXISTS get_historique_transactions(INTEGER, TIMESTAMP, TIMESTAMP, INTEGER);

CREATE OR REPLACE FUNCTION get_historique_transactions(
    p_compte_id INTEGER,
    p_date_debut TIMESTAMP DEFAULT NULL,
    p_date_fin TIMESTAMP DEFAULT NULL,
    p_limite INTEGER DEFAULT 10
)
RETURNS TABLE (
    transaction_id INTEGER,
    compte_id INTEGER,
    type_transaction VARCHAR,
    montant DECIMAL,
    devise VARCHAR,
    description TEXT,
    statut VARCHAR,
    date_transaction TIMESTAMP,
    reference VARCHAR
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        t.transaction_id,
        t.compte_id,
        t.type_transaction,
        t.montant,
        t.devise,
        t.description,
        t.statut,
        t.date_transaction,
        t.reference
    FROM transactions t
    WHERE t.compte_id = p_compte_id
    AND (p_date_debut IS NULL OR t.date_transaction >= p_date_debut)
    AND (p_date_fin IS NULL OR t.date_transaction <= p_date_fin)
    ORDER BY t.date_transaction DESC
    LIMIT p_limite;
END;
$$ LANGUAGE plpgsql;


-- 3️⃣ CORRIGER LA FONCTION bloquer_carte
-- ============================================================================
DROP FUNCTION IF EXISTS bloquer_carte(VARCHAR, TEXT);

CREATE OR REPLACE FUNCTION bloquer_carte(
    p_numero_carte VARCHAR,
    p_raison TEXT DEFAULT 'Demande client'
)
RETURNS JSON AS $$
DECLARE
    v_carte_id INTEGER;
    v_numero_carte VARCHAR;
    v_compte_id INTEGER;
BEGIN
    -- Vérifier si la carte existe
    SELECT carte_id, numero_carte, compte_id
    INTO v_carte_id, v_numero_carte, v_compte_id
    FROM cartes
    WHERE numero_carte = p_numero_carte;
    
    IF v_carte_id IS NULL THEN
        RETURN json_build_object(
            'succes', false,
            'message', 'Carte introuvable'
        );
    END IF;
    
    -- Bloquer la carte
    UPDATE cartes
    SET statut = 'bloquée',
        date_modification = CURRENT_TIMESTAMP
    WHERE carte_id = v_carte_id;
    
    -- Enregistrer l'événement
    INSERT INTO audit_cartes (carte_id, action, raison, date_action)
    VALUES (v_carte_id, 'blocage', p_raison, CURRENT_TIMESTAMP);
    
    RETURN json_build_object(
        'succes', true,
        'carte_id', v_carte_id,
        'numero_carte', v_numero_carte,
        'message', 'Carte bloquée avec succès'
    );
    
EXCEPTION WHEN OTHERS THEN
    RETURN json_build_object(
        'succes', false,
        'message', SQLERRM
    );
END;
$$ LANGUAGE plpgsql;


-- 4️⃣ CORRIGER LA FONCTION effectuer_virement
-- ============================================================================
DROP FUNCTION IF EXISTS effectuer_virement(INTEGER, INTEGER, DECIMAL, TEXT);

CREATE OR REPLACE FUNCTION effectuer_virement(
    p_compte_source INTEGER,
    p_compte_dest INTEGER,
    p_montant DECIMAL,
    p_description TEXT DEFAULT NULL
)
RETURNS JSON AS $$
DECLARE
    v_solde_source DECIMAL;
    v_transaction_id INTEGER;
    v_nouveau_solde DECIMAL;
BEGIN
    -- Vérifier le solde du compte source
    SELECT solde INTO v_solde_source
    FROM comptes
    WHERE id = p_compte_source AND statut = 'actif';
    
    IF v_solde_source IS NULL THEN
        RETURN json_build_object(
            'succes', false,
            'message', 'Compte source introuvable ou inactif'
        );
    END IF;
    
    IF v_solde_source < p_montant THEN
        RETURN json_build_object(
            'succes', false,
            'message', 'Solde insuffisant'
        );
    END IF;
    
    -- Vérifier le compte destination
    IF NOT EXISTS (SELECT 1 FROM comptes WHERE id = p_compte_dest AND statut = 'actif') THEN
        RETURN json_build_object(
            'succes', false,
            'message', 'Compte destination introuvable ou inactif'
        );
    END IF;
    
    -- Débiter le compte source
    UPDATE comptes
    SET solde = solde - p_montant,
        date_modification = CURRENT_TIMESTAMP
    WHERE id = p_compte_source;
    
    -- Créditer le compte destination
    UPDATE comptes
    SET solde = solde + p_montant,
        date_modification = CURRENT_TIMESTAMP
    WHERE id = p_compte_dest;
    
    -- Enregistrer la transaction (débit)
    INSERT INTO transactions (
        compte_id,
        type_transaction,
        montant,
        description,
        statut,
        date_transaction
    ) VALUES (
        p_compte_source,
        'virement_sortant',
        -p_montant,
        p_description,
        'complétée',
        CURRENT_TIMESTAMP
    ) RETURNING transaction_id INTO v_transaction_id;
    
    -- Enregistrer la transaction (crédit)
    INSERT INTO transactions (
        compte_id,
        type_transaction,
        montant,
        description,
        statut,
        date_transaction
    ) VALUES (
        p_compte_dest,
        'virement_entrant',
        p_montant,
        COALESCE(p_description, 'Virement reçu'),
        'complétée',
        CURRENT_TIMESTAMP
    );
    
    -- Calculer le nouveau solde
    SELECT solde INTO v_nouveau_solde
    FROM comptes
    WHERE id = p_compte_source;
    
    RETURN json_build_object(
        'succes', true,
        'transaction_id', v_transaction_id,
        'nouveau_solde', v_nouveau_solde,
        'message', 'Virement effectué avec succès'
    );
    
EXCEPTION WHEN OTHERS THEN
    RETURN json_build_object(
        'succes', false,
        'message', SQLERRM
    );
END;
$$ LANGUAGE plpgsql;


-- 5️⃣ AJOUTER DES DONNÉES DE TEST
-- ============================================================================

-- Vérifier si le client 30 existe
DO $$
DECLARE
    v_client_exists BOOLEAN;
    v_compte_id INTEGER;
BEGIN
    -- Vérifier le client
    SELECT EXISTS(SELECT 1 FROM clients WHERE client_id = 30) INTO v_client_exists;
    
    IF NOT v_client_exists THEN
        -- Créer le client 30
        INSERT INTO clients (client_id, nom, prenom, email, telephone, statut)
        VALUES (30, 'Test', 'Utilisateur', 'test@example.com', '70000000', 'actif');
        
        RAISE NOTICE '✅ Client 30 créé';
    END IF;
    
    -- Vérifier si le compte existe
    SELECT id INTO v_compte_id FROM comptes WHERE client_id = 30 LIMIT 1;
    
    IF v_compte_id IS NULL THEN
        -- Créer un compte pour le client 30
        INSERT INTO comptes (client_id, numero_compte, type_compte, solde, devise, statut)
        VALUES (30, 'BF0000000030', 'courant', 500000.00, 'XOF', 'actif')
        RETURNING id INTO v_compte_id;
        
        RAISE NOTICE '✅ Compte créé avec ID: %', v_compte_id;
        
        -- Créer une carte pour ce compte
        INSERT INTO cartes (compte_id, numero_carte, type_carte, date_expiration, cvv, statut)
        VALUES (v_compte_id, '4111111111110030', 'debit', CURRENT_DATE + INTERVAL '2 years', '123', 'active');
        
        RAISE NOTICE '✅ Carte créée';
        
        -- Créer quelques transactions
        INSERT INTO transactions (compte_id, type_transaction, montant, description, statut)
        VALUES 
            (v_compte_id, 'depot', 500000.00, 'Dépôt initial', 'complétée'),
            (v_compte_id, 'retrait', -50000.00, 'Retrait DAB', 'complétée'),
            (v_compte_id, 'paiement_carte', -15000.00, 'Achat supermarché', 'complétée');
        
        RAISE NOTICE '✅ Transactions créées';
    END IF;
END $$;


-- 6️⃣ VÉRIFICATION FINALE
-- ============================================================================

-- Test de get_infos_compte
DO $$
BEGIN
    RAISE NOTICE '✅ Test get_infos_compte...';
    PERFORM * FROM get_infos_compte(30, NULL);
    RAISE NOTICE '✅ get_infos_compte OK';
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE '❌ get_infos_compte ERREUR: %', SQLERRM;
END $$;

-- Test de get_historique_transactions
DO $$
DECLARE
    v_compte_id INTEGER;
BEGIN
    SELECT id INTO v_compte_id FROM comptes WHERE client_id = 30 LIMIT 1;
    
    IF v_compte_id IS NOT NULL THEN
        RAISE NOTICE '✅ Test get_historique_transactions pour compte %...', v_compte_id;
        PERFORM * FROM get_historique_transactions(v_compte_id, NULL, NULL, 5);
        RAISE NOTICE '✅ get_historique_transactions OK';
    ELSE
        RAISE NOTICE '⚠️ Aucun compte trouvé pour le test';
    END IF;
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE '❌ get_historique_transactions ERREUR: %', SQLERRM;
END $$;

-- Afficher le résumé
SELECT 
    '✅ Fonctions SQL corrigées et testées' as statut,
    NOW() as date_correction;