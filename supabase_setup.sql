-- شغّل الكود ده مرة واحدة في Supabase SQL Editor

create table if not exists public.prayer_logs (
    username text not null check (username in ('youssef', 'adam')),
    prayer_date date not null,
    prayer_name text not null check (
        prayer_name in ('الفجر 🌅', 'الظهر ☀️', 'العصر 🌤️', 'المغرب 🌇', 'العشاء 🌙')
    ),
    status text not null,
    points integer not null check (points in (0, 3, 5)),
    updated_at timestamptz not null default now(),
    primary key (username, prayer_date, prayer_name)
);

-- كل الوصول لقاعدة البيانات هيتم من كود Python على السيرفر باستخدام Secret/Service Role Key.
-- فعّل RLS ولا تعمل policies لـ anon أو authenticated.
alter table public.prayer_logs enable row level security;

-- صلاحية للسيرفر باستخدام service_role key فقط.
grant all on table public.prayer_logs to service_role;
