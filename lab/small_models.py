"""Three small models that really learn from data. They are not language models.

They sort customer questions into topics, so that a comparison can produce real
results without accounts or keys. Each one learns from labeled example questions.
"""

import math
import re
from collections import Counter, defaultdict


def _terms(text):
    words = re.findall(r"[a-z0-9']+", text.lower())
    return words + [f"{a} {b}" for a, b in zip(words, words[1:])]


class WordCounts:
    """Naive Bayes: which topic most often uses these words and word pairs?"""

    def __init__(self, examples, per_topic=None):
        self.counts, seen = defaultdict(Counter), Counter()
        for text, topic in examples:
            if per_topic is None or seen[topic] < per_topic:
                seen[topic] += 1
                self.counts[topic].update(_terms(text))
        self.known = {term for counts in self.counts.values() for term in counts}
        self.totals = {topic: sum(counts.values()) for topic, counts in self.counts.items()}

    def __call__(self, text):
        terms = [term for term in _terms(text) if term in self.known]

        def likelihood(topic):
            counts, size = self.counts[topic], self.totals[topic] + 0.1 * len(self.known)
            return sum(math.log((counts[term] + 0.1) / size) for term in terms)

        return max(sorted(self.counts), key=likelihood)


class NearestExamples:
    """Finds the most similar example questions and lets them vote."""

    def __init__(self, examples, votes=5):
        self.votes, self.topics, self.index = votes, [], defaultdict(list)
        documents = [Counter(_terms(text)) for text, _ in examples]
        seen = Counter(term for document in documents for term in document)
        self.weight = {term: math.log(len(documents) / count) for term, count in seen.items()}
        for number, (document, (_, topic)) in enumerate(zip(documents, examples)):
            self.topics.append(topic)
            for term, value in self._scale(document).items():
                self.index[term].append((number, value))

    def _scale(self, document):
        values = {term: count * self.weight[term] for term, count in document.items() if term in self.weight}
        length = math.sqrt(sum(value * value for value in values.values())) or 1
        return {term: value / length for term, value in values.items()}

    def __call__(self, text):
        scores = defaultdict(float)
        for term, value in self._scale(Counter(_terms(text))).items():
            for number, other in self.index[term]:
                scores[number] += value * other
        tally = defaultdict(float)
        for number in sorted(scores, key=lambda n: (-scores[n], n))[:self.votes]:
            tally[self.topics[number]] += scores[number]
        return max(sorted(tally), key=tally.get) if tally else self.topics[0]
