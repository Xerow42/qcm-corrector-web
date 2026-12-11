
BEGIN;

DO $$
BEGIN
    IF current_database() <> 'qcm_security_test'
       OR current_user <> 'qcm_test' THEN
        RAISE EXCEPTION 'Wrong test database';
    END IF;
END
$$;

INSERT INTO matiere (
    intitule, coefficient, id_classe, id_enseignant
)
VALUES ('TEST-Mathematics', 5.0, 1, 8)
ON CONFLICT (intitule, id_classe)
DO UPDATE SET
    coefficient = EXCLUDED.coefficient,
    id_enseignant = EXCLUDED.id_enseignant,
    updated_at = now()
WHERE (
    'enseignant' = 'admin'
    OR matiere.id_enseignant = EXCLUDED.id_enseignant
)
RETURNING id_matiere, id_enseignant;

SELECT intitule, coefficient, id_enseignant
FROM matiere
WHERE intitule = 'TEST-Mathematics';

ROLLBACK;
