CREATE TABLE public.article_reactions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    user_id uuid NOT NULL
        REFERENCES auth.users(id)
        ON DELETE CASCADE,

    article_id bigint NOT NULL
        REFERENCES public.articles(id)
        ON DELETE CASCADE,

    reaction text NOT NULL
        CHECK (reaction IN ('like', 'dislike')),

    created_at timestamptz NOT NULL DEFAULT now(),

    UNIQUE (user_id, article_id)
);

CREATE INDEX article_reactions_article_idx
ON public.article_reactions(article_id);