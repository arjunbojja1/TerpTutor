# Loaded by pytest before any test module is imported.
# Seeds NOTES with static (weight, text) tuples so tests never hit the real website.

import backend.main as _m

_m.NOTES = {
    # weight=2: simulates slides-table gold-standard content
    "https://t/networking": (
        2,
        "Computer networking covers TCP/IP, the foundational protocol suite for "
        "internet communication. "
        "The OSI model has seven layers: physical, data link, network, transport, "
        "session, presentation, and application. "
        "Routing uses algorithms like OSPF and BGP to forward packets. "
        "DNS translates human-readable domain names into IP addresses.",
    ),
    "https://t/python": (
        2,
        "Python is a dynamically typed interpreted language with clean syntax. "
        "Functions are defined with the def keyword and support default arguments. "
        "List comprehensions provide concise list creation: [x * 2 for x in range(10)]. "
        "Core data types include integers, floats, strings, lists, tuples, and dicts.",
    ),
    # weight=1: simulates general-crawl content
    "https://t/algorithms": (
        1,
        "Big-O notation describes the worst-case time complexity of an algorithm. "
        "Sorting algorithms include bubble sort O(n^2) and merge sort O(n log n). "
        "Binary search runs in O(log n) time on a sorted array. "
        "Recursion solves problems by calling itself with a smaller subproblem.",
    ),
    "https://t/privacy": (
        1,
        "GDPR is a regulation governing how personal data is collected and processed. "
        "Data minimization means collecting only the data strictly necessary for a purpose. "
        "Encryption at rest protects stored data from unauthorized access.",
    ),
}
