"""Starter checklists seeded into new projects, keyed by project type."""

TEMPLATES = {
    "engagement": [
        "Review scope and rules of engagement",
        "Passive recon: DNS, subdomains, ASN, exposed services",
        "Port scan and service enumeration",
        "Web app mapping (endpoints, auth, sessions)",
        "Identify and exploit vulnerabilities",
        "Document findings with proof-of-concept",
        "Draft report",
    ],
    "ctf": [
        "Read the challenge description carefully",
        "Enumerate targets and services",
        "Collect notes and artifacts",
        "Exploit and capture the flag",
        "Write the writeup",
    ],
    "bugbounty": [
        "Read the program scope and rules",
        "Enumerate subdomains and assets in scope",
        "Map the attack surface",
        "Hunt for vulnerabilities",
        "Submit report with clear reproduction steps",
    ],
    "tooling": [
        "Define the tool's purpose and users",
        "Set up the repo and skeleton",
        "Implement core functionality",
        "Write tests",
        "Write docs and usage examples",
    ],
    "research": [
        "Outline the topic and questions",
        "Collect references and resources",
        "Run experiments / lab work",
        "Take notes and record results",
        "Write up findings",
    ],
}
