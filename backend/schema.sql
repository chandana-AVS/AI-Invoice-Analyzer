-- ============================================================================
-- AI Invoice Analyzer — Supabase schema
-- Run this in: Supabase Dashboard -> SQL Editor -> New query -> Run
-- ============================================================================

-- pgvector for embeddings / semantic search
create extension if not exists vector;

-- ---------------------------------------------------------------------------
-- invoices: one row per uploaded invoice
-- ---------------------------------------------------------------------------
create table if not exists invoices (
    id                    uuid primary key default gen_random_uuid(),
    user_id               uuid references auth.users(id) on delete cascade,
    invoice_number        text,
    vendor_name           text,
    gstin                 text,
    invoice_date          date,
    subtotal              numeric(12,2),
    gst_amount            numeric(12,2),
    total_amount          numeric(12,2),
    file_path             text,
    file_hash             text,
    is_duplicate          boolean default false,
    duplicate_of          uuid references invoices(id) on delete set null,
    duplicate_confidence  numeric(5,2),
    created_at            timestamptz default now()
);

create index if not exists invoices_user_idx on invoices(user_id);
create index if not exists invoices_hash_idx on invoices(file_hash);

-- ---------------------------------------------------------------------------
-- invoice_chunks: text chunks + embeddings for RAG search
-- text-embedding-004 (Gemini) produces 768-dim vectors
-- ---------------------------------------------------------------------------
create table if not exists invoice_chunks (
    id          uuid primary key default gen_random_uuid(),
    invoice_id  uuid references invoices(id) on delete cascade,
    content     text,
    embedding   vector(768)
);

-- Approximate-nearest-neighbour index for fast cosine similarity.
create index if not exists invoice_chunks_embedding_idx
    on invoice_chunks using ivfflat (embedding vector_cosine_ops)
    with (lists = 100);

-- ---------------------------------------------------------------------------
-- Row Level Security: every user only sees their own data
-- ---------------------------------------------------------------------------
alter table invoices enable row level security;
alter table invoice_chunks enable row level security;

drop policy if exists "own invoices" on invoices;
create policy "own invoices"
    on invoices for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

drop policy if exists "own invoice chunks" on invoice_chunks;
create policy "own invoice chunks"
    on invoice_chunks for all
    using (
        exists (
            select 1 from invoices i
            where i.id = invoice_chunks.invoice_id and i.user_id = auth.uid()
        )
    );

-- ---------------------------------------------------------------------------
-- RPC: semantic search over invoice_chunks (cosine similarity)
-- Called by the backend's rag.search(). Runs as the calling user, so RLS
-- still scopes results to that user's invoices.
-- ---------------------------------------------------------------------------
create or replace function match_invoice_chunks (
    query_embedding vector(768),
    match_count int default 5
)
returns table (
    id uuid,
    invoice_id uuid,
    content text,
    similarity float
)
language sql stable
as $$
    select
        c.id,
        c.invoice_id,
        c.content,
        1 - (c.embedding <=> query_embedding) as similarity
    from invoice_chunks c
    order by c.embedding <=> query_embedding
    limit match_count;
$$;

-- ---------------------------------------------------------------------------
-- Storage bucket for raw invoice files
-- (You can also create this in Dashboard -> Storage -> New bucket "invoices")
-- ---------------------------------------------------------------------------
insert into storage.buckets (id, name, public)
values ('invoices', 'invoices', false)
on conflict (id) do nothing;

-- Storage RLS: users manage only files inside their own user-id folder.
drop policy if exists "own files read" on storage.objects;
create policy "own files read"
    on storage.objects for select
    using (bucket_id = 'invoices' and (storage.foldername(name))[1] = auth.uid()::text);

drop policy if exists "own files insert" on storage.objects;
create policy "own files insert"
    on storage.objects for insert
    with check (bucket_id = 'invoices' and (storage.foldername(name))[1] = auth.uid()::text);
