-- Receipts come from the peer's poll cursor (delivered) and from what their screen showed (seen).
-- members.token stores a SHA-256 hash of the member token, never the token itself.
alter table members add column delivered_id bigint not null default 0;
alter table members add column seen_id bigint not null default 0;
create index on members(room_code);
create index on rooms(expires_at);
