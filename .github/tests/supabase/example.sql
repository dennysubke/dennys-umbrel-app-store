create table public.venues (id integer primary key, name text not null, city text, capacity integer);
create table public.speakers (id integer primary key, name text, specialty text);
create table public.sessions_list (
  id integer generated always as identity primary key,
  title text not null,
  track text,
  starts_at time,
  seats integer,
  status text,
  venue_id integer references venues,
  speaker_id integer references speakers
);
create table public.attendees (id integer primary key, name text, city text);
create table public.tickets (id integer primary key, session_id integer references sessions_list, attendee_id integer references attendees);
insert into venues values (1,'Harbor Hall','Bremen',180),(2,'Studio North','Hamburg',90),(3,'The Lighthouse','Kiel',120);
insert into speakers values (1,'Sam Rivera','Design'),(2,'Robin Lee','Engineering'),(3,'Alex Green','Product');
insert into sessions_list(title,track,starts_at,seats,status,venue_id,speaker_id) values
('Designing for accessibility','Design','09:00',120,'Confirmed',1,1),
('A first look at Postgres','Engineering','09:30',80,'Confirmed',2,2),
('From prototype to product','Product','10:00',100,'Waitlist',3,3),
('Design systems in practice','Design','10:30',90,'Confirmed',2,1),
('Building realtime dashboards','Engineering','11:00',140,'Confirmed',1,2),
('Product research workshop','Product','11:30',45,'Waitlist',3,3),
('Typography on the web','Design','13:00',60,'Confirmed',2,1),
('Inside a database index','Engineering','13:30',110,'Confirmed',3,2),
('Testing an early release','Product','14:00',90,'Draft',2,3),
('Working with color','Design','14:30',120,'Confirmed',1,1),
('A practical guide to APIs','Engineering','15:00',100,'Confirmed',3,2),
('Finding your first users','Product','15:30',50,'Draft',2,3),
('Interactive maps','Design','16:00',75,'Confirmed',3,1),
('The future of open source','Engineering','16:30',160,'Waitlist',1,2);
alter table sessions_list enable row level security;
create policy "Read the conference schedule" on sessions_list for select to anon, authenticated using (status = 'Confirmed');
grant select on sessions_list to anon, authenticated, service_role;
alter table venues enable row level security;
alter table speakers enable row level security;
alter table attendees enable row level security;
alter table tickets enable row level security;
notify pgrst, 'reload schema';
