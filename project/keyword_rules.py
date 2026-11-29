"""Keyword benchmark from the frozen collection pipeline."""
import re

RULES = {
    "CORS_Error": [
        (r"\bcors\b", 3), (r"access-control-(?:allow|expose)-[a-z-]+", 3), (r"\bpreflight\b", 3),
        (r"cross[- ]origin", 2), (r"same[- ]origin", 2), (r"\bwithcredentials\b", 1),
    ],
    "Authentication": [
        (r"\bjwt\b|json ?web ?token|jsonwebtoken", 3),
        (r"tokenexpirederror|jsonwebtokenerror|invalid signature|(?:token|jwt)\W+(?:\w+\W+){0,3}(?:expired|invalid|malformed)", 3),
        (r"\bpassport\b", 2), (r"\b(?:log ?in|log ?out|sign ?in|sign ?out|signin|signout)\b", 2),
        (r"\bunauthori[sz]ed\b|\b401\b", 2), (r"\b(?:authenticat\w*|authoriz\w*)\b", 2),
        (r"\b(?:oauth\d?|refresh token|access token|bearer)\b", 2),
        (r"\bsession\b", 1), (r"\b(?:bcrypt|password)\b", 1), (r"\bcookie\b", 1), (r"\b403\b|forbidden", 1),
    ],
    "Database_Connection": [
        (r"mongooseserverselectionerror|mongoserverselectionerror|mongonetwork\w*error|mongoparseerror", 4),
        (r"mongoose\.(?:connect|createconnection)|mongoclient\.connect", 3),
        (r"econnrefused|enotfound|etimedout|querysrv", 2),
        (r"buffering timed out", 4),
        (r"\bconnect\w*\W+(?:\w+\W+){0,6}(?:timed? ?out|timeout|refused|closed|reset|lost|fail\w*)", 3),
        (r"\b(?:replica ?set|atlas|mongodb\+srv|mongodb://)", 2),
        (r"servers?electiontimeoutms|connecttimeoutms|sockettimeoutms|maxpoolsize|poolsize", 2),
        (r"topology (?:was )?destroyed", 3), (r"\b(?:reconnect\w*|disconnect\w*)\b", 2),
        (r"\b(?:mongo|mongodb|mongoose)\b", 1),
    ],
    "State_Management": [
        (r"\b(?:usestate|usereducer|usecontext|useselector|usedispatch|usestore)\b", 3),
        (r"\b(?:redux|zustand|mobx|recoil|jotai)\b", 2),
        (r"too many re-?renders|infinite (?:loop|render)", 3),
        (r"\bstale\b|state (?:is )?not updat\w+|not updating|(?:does(?: not|n'?t)|doesnt) update|not re-?render\w*|\bre-?render\w*", 3),
        (r"\b(?:persist\w*|rehydrat\w*)\b", 2),
        (r"\b(?:reducer|selector|dispatch|store|context)\b", 1), (r"\bstate\b", 1),
        (r"\buseeffect\b", 1), (r"\b(?:optimistic|cache|invalidat\w+|refetch)\b", 1),
    ],
    "API_Error": [
        (r"\b(?:axios|fetch|xhr|xmlhttprequest|http request|request failed|status code)\b", 2),
        (r"network ?error|err_network|econnreset|socket hang up|failed to fetch", 3),
        (r"cannot (?:get|post|put|delete)\b", 3),
        (r"\b(?:400|404|405|413|415|422|500|502|503|504)\b", 1),
        (r"bad request|not found|internal server error|payload too large", 2),
        (r"\b(?:req\.body|res\.(?:send|json|status)|body-?parser|multipart|form-?data|content-type|boundary)\b", 2),
        (r"unexpected token\W+(?:\w+\W+){0,4}json|json parse|invalid json", 2),
        (r"\b(?:interceptor|timeout|payload|endpoint|route|middleware|headers?)\b", 1),
    ],
}
COMPILED = {c: [(re.compile(p, re.I), w) for p, w in pats] for c, pats in RULES.items()}


def propose_label(title, body_head):
    """Return (label, confidence, top_score, margin) from keyword evidence."""
    scores = {}
    for c, pats in COMPILED.items():
        t = sum(w for rx, w in pats if rx.search(title))
        b = sum(w for rx, w in pats if rx.search(body_head))
        scores[c] = 3 * t + min(b, 12)
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    (c1, s1), (_, s2) = ranked[0], ranked[1]
    margin = s1 - s2
    if s1 >= 9 and margin >= 5:
        conf = "high"
    elif s1 >= 5 and margin >= 3:
        conf = "medium"
    else:
        conf = "low"
    return c1, conf, s1, margin
