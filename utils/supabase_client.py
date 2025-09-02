from supabase import create_client
import config

supabase = create_client(config.SUPABASE_URL, config.SUPABASE_KEY)


def add_question(question, a, b, c, d, correct, explanation, creator_id):
    return (
        supabase.table("questions")
        .insert(
            {
                "question": question,
                "option_a": a,
                "option_b": b,
                "option_c": c,
                "option_d": d,
                "correct_option": correct.upper(),
                "explanation": explanation,
                "creator_id": str(creator_id),
            }
        )
        .execute()
    )


def get_question(q_id):
    res = supabase.table("questions").select("*").eq("id", q_id).execute()
    return res.data[0] if res.data else None


def record_response(q_id, user_id, answer, is_correct):
    supabase.table("responses").insert(
        {
            "question_id": q_id,
            "user_id": str(user_id),
            "answer": answer.upper(),
            "is_correct": is_correct,
        }
    ).execute()


def get_stats(q_id):
    correct = (
        supabase.table("responses")
        .select("*", count="exact")
        .eq("question_id", q_id)
        .eq("is_correct", True)
        .execute()
        .count
    )
    total = (
        supabase.table("responses")
        .select("*", count="exact")
        .eq("question_id", q_id)
        .execute()
        .count
    )
    return correct, total


def has_voted_for_option(q_id, user_id, choice):
    """
    Checks if a user has already submitted a response for a specific question
    with a specific answer choice.
    """
    res = (
        supabase.table("responses")
        .select("*")
        .eq("question_id", q_id)
        .eq("user_id", str(user_id))
        .eq("answer", choice)
        .execute()
    )
    return len(res.data) > 0
