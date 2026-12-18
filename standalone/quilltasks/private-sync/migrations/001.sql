CREATE TABLE vault (
 id uuid PRIMARY KEY,
 sequence bigint NOT NULL DEFAULT 0,
 recovery_box bytea NOT NULL,
 recovery_hash bytea NOT NULL
);
CREATE TABLE member (
 vault_id uuid REFERENCES vault, subject text NOT NULL,
 PRIMARY KEY(vault_id,subject)
);
CREATE TABLE device (
 vault_id uuid NOT NULL, subject text NOT NULL, id uuid NOT NULL,
 credential_hash bytea NOT NULL, public_key bytea NOT NULL,
 wrapped_key bytea, revoked boolean NOT NULL DEFAULT false,
 PRIMARY KEY(vault_id,id),
 FOREIGN KEY(vault_id,subject) REFERENCES member
);
CREATE TABLE event (
 vault_id uuid REFERENCES vault, sequence bigint NOT NULL,
 id uuid NOT NULL, ciphertext bytea NOT NULL,
 PRIMARY KEY(vault_id,sequence), UNIQUE(vault_id,id)
);
