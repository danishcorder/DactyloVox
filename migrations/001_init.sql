-- DactyloVox rooms: TEXT ONLY. Never store video, audio or hand landmarks.
create table rooms(
  code text primary key, created_at timestamptz default now(),
  expires_at timestamptz not null default now() + interval '12 hours');

create table members(
  token text primary key, room_code text references rooms(code) on delete cascade,
  role text check (role in ('signer','hearing')), lang text default 'en', last_seen timestamptz default now());

create table messages(
  id bigserial primary key, room_code text references rooms(code) on delete cascade,
  role text not null, kind text not null check (kind in ('sentence','word','caption','reply','sos','ack')),
  text text not null check (length(text) <= 400), lang text, client_id text not null,
  created_at timestamptz default now(), unique(room_code, client_id));

create table live(
  room_code text references rooms(code) on delete cascade, role text, text text,
  updated_at timestamptz default now(), primary key(room_code, role));

create index on messages(room_code, id);
