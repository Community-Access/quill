-- Run as migration owner after migrations. Runtime login is provisioned separately.
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO quill_runtime;
GRANT SELECT,INSERT ON member,event TO quill_runtime;
GRANT SELECT,INSERT,UPDATE(sequence) ON vault TO quill_runtime;
GRANT SELECT,INSERT,UPDATE(wrapped_key,revoked) ON device TO quill_runtime;
