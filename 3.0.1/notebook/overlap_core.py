"""Choose adjoining sections with the actual caller-provided tokenizer."""


def edge(text, k, goal, count, sign):
    lim = len(text) - k if sign == 1 else k

    def length(n):
        return count(text[k : k + n] if sign == 1 else text[k - n : k])

    if not lim or not goal:
        return k
    hi = min(lim, goal * 7)
    lo = 0
    while hi < lim and length(hi) < goal:
        hi = min(lim, hi * 2)
    while hi - lo > 1:
        mid = (hi + lo) // 2
        if length(mid) < goal:
            lo = mid
        else:
            hi = mid
    return k + sign * hi


def fitter(reader, goal, stats):
    if goal not in (1000, 2000):
        raise ValueError("unexpected overlap")

    def fit(client, question, text, start, cap, source_tokens=None):
        density = len(text) / source_tokens if source_tokens else 3
        size = min(
            len(text) - start, max(1, int((cap - goal) * min(6, density) * 0.99))
        )
        left = edge(text, start, goal // 2, client.tokens, -1)
        while size:
            end = start + size
            right = edge(text, end, goal // 2, client.tokens, 1)
            payload = reader.request(question, {"document": text[left:right]}, True)
            count = client.measure(payload)
            budget = min(cap, client.window - payload["max_tokens"] - reader.SLACK)
            if count <= budget:
                common = (
                    client.tokens(text[left : stats[-1]["shown"][1]])
                    if stats and start
                    else 0
                )
                stats.append(
                    {
                        "chars": [start, end],
                        "shown": [left, right],
                        "overlap": common,
                        "tokens": count,
                    }
                )
                return end, left, right, payload, count
            size = (
                min(size - 1, max(1, int(size * 0.987 * budget / count)))
                if size > 1
                else 0
            )
        raise reader.Refusal("No room in this window")

    return fit
