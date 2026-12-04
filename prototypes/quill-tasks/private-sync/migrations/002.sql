ALTER TABLE member ENABLE ROW LEVEL SECURITY;
ALTER TABLE device ENABLE ROW LEVEL SECURITY;
ALTER TABLE vault ENABLE ROW LEVEL SECURITY;
ALTER TABLE event ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_member ON member USING(subject=current_setting('quill.subject',true));
CREATE POLICY own_device ON device USING(subject=current_setting('quill.subject',true));
CREATE POLICY own_vault ON vault USING (
 EXISTS (SELECT 1 FROM member m WHERE m.vault_id=vault.id)
);
CREATE POLICY bootstrap ON vault FOR INSERT WITH CHECK (
 id=NULLIF(current_setting('quill.bootstrap',true),'')::uuid
);
CREATE POLICY own_event ON event USING (
 EXISTS (SELECT 1 FROM member m WHERE m.vault_id=event.vault_id)
);
