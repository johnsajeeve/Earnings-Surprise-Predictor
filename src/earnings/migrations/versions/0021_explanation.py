"""explanation and claim_label (Product Section 11; Explanation Agent AG-21, AG-26; Database DB-17;
API and Serving SV-06; decision C-83).

An explanation row is the job (its id is the job id). Its key is the prediction, the prompt version
and the model version, so a second request for the same key finds the first. The status moves
forward only: pending, running, then complete or failed. The API role may insert a pending row
and nothing else (DB-02); when the queue is down it marks that one row failed through
`fail_queued_explanation`, which changes nothing but a pending row to failed.

Revision ID: 0021
Revises: 0020
"""

from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE explanation (
            explanation_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            prediction_id bigint NOT NULL REFERENCES prediction (prediction_id),
            prompt_version text NOT NULL
                CONSTRAINT explanation_prompt CHECK (prompt_version <> ''),
            llm_model_version text NOT NULL
                CONSTRAINT explanation_model CHECK (llm_model_version <> ''),
            job_status text NOT NULL DEFAULT 'pending'
                CONSTRAINT explanation_status
                CHECK (job_status IN ('pending', 'running', 'complete', 'failed')),
            verification_status text
                CONSTRAINT explanation_verification
                CHECK (verification_status IN ('verified', 'partially verified')),
            summary text,
            features jsonb,
            citations jsonb,
            generation_settings jsonb,
            input_tokens integer CONSTRAINT explanation_tin CHECK (input_tokens >= 0),
            output_tokens integer CONSTRAINT explanation_tout CHECK (output_tokens >= 0),
            cost_usd numeric(12, 6) CONSTRAINT explanation_cost CHECK (cost_usd >= 0),
            failure_reason text,
            created_at timestamptz NOT NULL DEFAULT now(),
            completed_at timestamptz,
            CONSTRAINT explanation_key UNIQUE (prediction_id, prompt_version, llm_model_version),
            CONSTRAINT explanation_complete CHECK (
                job_status <> 'complete'
                OR (verification_status IS NOT NULL AND completed_at IS NOT NULL)),
            CONSTRAINT explanation_failed CHECK (
                job_status <> 'failed' OR (failure_reason IS NOT NULL AND completed_at IS NOT NULL))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE claim_label (
            claim_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            explanation_id bigint NOT NULL REFERENCES explanation (explanation_id),
            feature text NOT NULL,
            claim_text text NOT NULL,
            label text NOT NULL,
            reason text NOT NULL,
            evidence_ids jsonb NOT NULL,
            verification_status text NOT NULL
                CONSTRAINT claim_status CHECK (verification_status IN ('verified', 'removed')),
            failed_check text
                CONSTRAINT claim_check CHECK (failed_check IN
                    ('rank', 'sign', 'citation', 'value', 'leak')),
            CONSTRAINT claim_removed_names_check CHECK (
                (verification_status = 'removed') = (failed_check IS NOT NULL))
        )
        """
    )
    op.execute("CREATE INDEX claim_label_explanation ON claim_label (explanation_id)")
    # the status moves forward only, and every row is born pending
    op.execute(
        """
        CREATE FUNCTION explanation_status_rule() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE
            old_rank integer;
            new_rank integer;
        BEGIN
            IF TG_OP = 'INSERT' THEN
                IF NEW.job_status <> 'pending' THEN
                    RAISE EXCEPTION 'an explanation is created pending';
                END IF;
                RETURN NEW;
            END IF;
            old_rank := CASE OLD.job_status WHEN 'pending' THEN 0 WHEN 'running' THEN 1 ELSE 2 END;
            new_rank := CASE NEW.job_status WHEN 'pending' THEN 0 WHEN 'running' THEN 1 ELSE 2 END;
            IF new_rank < old_rank OR (old_rank = 2 AND NEW.job_status <> OLD.job_status) THEN
                RAISE EXCEPTION 'a job never moves back from % to %',
                    OLD.job_status, NEW.job_status;
            END IF;
            RETURN NEW;
        END
        $$
        """
    )
    op.execute(
        "CREATE TRIGGER explanation_status BEFORE INSERT OR UPDATE ON explanation "
        "FOR EACH ROW EXECUTE FUNCTION explanation_status_rule()"
    )
    op.execute(
        """
        CREATE FUNCTION fail_queued_explanation(p_id bigint) RETURNS boolean
        LANGUAGE sql SECURITY DEFINER SET search_path = public AS $$
            WITH changed AS (
                UPDATE explanation
                SET job_status = 'failed', failure_reason = 'queue unavailable',
                    completed_at = now()
                WHERE explanation_id = p_id AND job_status = 'pending'
                RETURNING 1
            )
            SELECT EXISTS (SELECT 1 FROM changed)
        $$
        """
    )
    op.execute("REVOKE ALL ON FUNCTION fail_queued_explanation(bigint) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION fail_queued_explanation(bigint) TO earnings_api")
    op.execute("GRANT INSERT ON explanation TO earnings_api")  # insert-only (DB-02)
    op.execute("GRANT USAGE ON SEQUENCE explanation_explanation_id_seq TO earnings_api")
    op.execute("REVOKE UPDATE ON claim_label FROM earnings_worker")  # claims are written once


def downgrade() -> None:
    op.execute("DROP FUNCTION fail_queued_explanation(bigint)")
    op.execute("DROP TABLE claim_label")
    op.execute("DROP TABLE explanation")
    op.execute("DROP FUNCTION explanation_status_rule()")
