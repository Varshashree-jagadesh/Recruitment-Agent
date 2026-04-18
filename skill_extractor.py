import spacy
from utils.skill_graph import skill_graph

nlp = spacy.load("en_core_web_sm")

base_skills = list(skill_graph.keys())

def extract_skills(text):

    text = text.lower()

    skills = []

    for skill in base_skills:
        if skill in text:
            skills.append(skill)

    expanded_skills = []

    for s in skills:
        expanded_skills.extend(skill_graph.get(s, []))

    return list(set(skills + expanded_skills))