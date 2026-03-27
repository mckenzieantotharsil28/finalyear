def calculate_score(candidate_skills, required_skills):
    """
    Ranks the candidate based on skill matching percentage.
    candidate_skills: Comma-separated string of skills
    required_skills: Comma-separated string of required skills
    returns: Float score (0-100)
    """
    if not candidate_skills or not required_skills:
        return 0.0
    
    cand_skills_list = [s.strip().lower() for s in candidate_skills.split(",")]
    req_skills_list = [s.strip().lower() for s in required_skills.split(",")]
    
    # Calculate intersection
    match_count = len(set(cand_skills_list).intersection(set(req_skills_list)))
    
    # Simple percentage based on how many required skills the candidate meets
    score = (match_count / len(req_skills_list)) * 100
    
    return round(score, 2)
