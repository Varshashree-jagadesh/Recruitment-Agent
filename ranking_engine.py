def compute_score(skill_match, semantic_score):

    skill_weight = 0.6
    semantic_weight = 0.4

    final_score = (skill_match * skill_weight) + (semantic_score * semantic_weight)

    return round(final_score * 100,2)


def explain_score(skill_match, semantic_score):

    explanation = []

    if skill_match > 0.5:
        explanation.append("Strong skill match")

    if semantic_score > 0.6:
        explanation.append("Relevant experience detected")

    if skill_match < 0.3:
        explanation.append("Missing key skills")

    return explanation