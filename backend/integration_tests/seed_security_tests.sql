BEGIN;

DO $$
BEGIN
    IF current_database() <> 'qcm_security_test'
       OR current_user <> 'qcm_test' THEN
        RAISE EXCEPTION 'Wrong test database or user';
    END IF;
END
$$;

INSERT INTO utilisateur (id_utilisateur, email, role)
VALUES
    (7, 'teacher7@example.com', 'enseignant'),
    (8, 'teacher8@example.com', 'enseignant');

INSERT INTO classe (id_classe, nom, niveau, annee_scolaire)
VALUES (1, 'TEST-Class', 'TEST', '2026-2027');

INSERT INTO matiere (
    id_matiere, intitule, coefficient, id_classe, id_enseignant
)
VALUES (1, 'TEST-Mathematics', 5.0, 1, 7);

INSERT INTO qcm (
    id_qcm, code, intitule, type_qcm, statut,
    id_createur, id_matiere, id_classe
)
VALUES (
    1, 'TEST-QCM-001', 'Original QCM',
    'classe', 'brouillon', 7, 1, 1
);

COMMIT;
