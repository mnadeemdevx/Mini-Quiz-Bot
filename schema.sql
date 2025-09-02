-- Questions table
create table if not exists questions (
    id bigserial primary key,
    question text not null,
    option_a text not null,
    option_b text not null,
    option_c text not null,
    option_d text not null,
    correct_option char(1) not null check (correct_option in ('A','B','C','D')),
    explanation text
);

-- Responses table
create table if not exists responses (
    id bigserial primary key,
    question_id bigint references questions(id) on delete cascade,
    user_id text not null,
    answer char(1) not null check (answer in ('A','B','C','D')),
    is_correct boolean not null,
    created_at timestamp default now()
);
