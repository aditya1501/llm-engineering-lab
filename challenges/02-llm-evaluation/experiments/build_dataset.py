"""Build datasets/code_ranking/v1.json: 12 tasks with four hand-written solutions each.

Gold order, best to worst:
  clean   correct, scales, readable
  messy   correct, scales, hard to read
  slow    correct, but too slow on a large input
  subtle  passes the visible tests, fails a hidden one (often the best-documented of the four)
"""

from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

OUT = Path(__file__).resolve().parents[3] / "datasets" / "code_ranking" / "v1.json"
GOLD_ORDER = ["clean", "messy", "slow", "subtle"]
DEFAULT_BUDGET = 200_000
TASKS: list[dict] = []


def t(args, expected=None, raises=None) -> dict:
    return {"args": args, "raises": raises} if raises else {"args": args, "expected": expected}


def scale(args_expr: str, expected_expr: str) -> dict:
    """Large inputs are stored as expressions to keep the dataset small."""
    return {"args_expr": args_expr, "expected_expr": expected_expr}


def task(id, function, prompt, bug, visible, hidden, scale_test, budget=DEFAULT_BUDGET, **solutions) -> None:
    assert list(solutions) == GOLD_ORDER
    TASKS.append({
        "id": id, "function": function, "prompt": prompt, "subtle_bug": bug, "step_budget": budget,
        "visible_tests": visible, "hidden_tests": hidden, "scale_tests": [scale_test],
        "solutions": {k: dedent(v).strip() for k, v in solutions.items()},
    })


task(
    "two_sum", "two_sum",
    "two_sum(nums, target): return [i, j] with i < j and nums[i] + nums[j] == target, choosing the smallest j. "
    "Return [] if there is no pair. An element cannot be paired with itself.",
    "pairs an element with itself",
    [t([[2, 7, 11, 15], 9], [0, 1]), t([[1, 2], 10], [])],
    [t([[3, 2, 4], 6], [1, 2]), t([[3, 3], 6], [0, 1]), t([[], 0], [])],
    scale("[list(range(3000)), -1]", "[]"),
    clean="""
        def two_sum(nums, target):
            first_index = {}
            for index, number in enumerate(nums):
                partner = first_index.get(target - number)
                if partner is not None:
                    return [partner, index]
                first_index.setdefault(number, index)
            return []
    """,
    messy="""
        def two_sum(nums, target):
            d = {}
            i = 0
            while i < len(nums):
                x = nums[i]
                if (target - x) in d:
                    r = [d[target - x], i]
                    return r
                if x not in d:
                    d[x] = i
                i = i + 1
            return []
    """,
    slow="""
        def two_sum(nums, target):
            for right in range(len(nums)):
                for left in range(right):
                    if nums[left] + nums[right] == target:
                        return [left, right]
            return []
    """,
    subtle='''
        def two_sum(nums, target):
            """Find two numbers that add up to target in O(n) using a lookup table."""
            # Build the full lookup table first so that every partner can be found.
            position_by_value = {number: index for index, number in enumerate(nums)}
            for index, number in enumerate(nums):
                partner = position_by_value.get(target - number)
                if partner is not None:
                    return sorted([index, partner])
            return []
    ''',
)

task(
    "merge_intervals", "merge_intervals",
    "merge_intervals(intervals): merge overlapping or touching [start, end] intervals and return them sorted by start. "
    "Do not change the input.",
    "shrinks an interval that contains the next one",
    [t([[[1, 3], [2, 6], [8, 10]]], [[1, 6], [8, 10]]), t([[[1, 2], [2, 4]]], [[1, 4]])],
    [t([[[1, 10], [2, 3]]], [[1, 10]]), t([[[5, 6], [1, 2]]], [[1, 2], [5, 6]]), t([[]], [])],
    scale("[[[i * 3, i * 3 + 1] for i in range(1500)]]", "[[i * 3, i * 3 + 1] for i in range(1500)]"),
    clean="""
        def merge_intervals(intervals):
            merged = []
            for start, end in sorted(intervals):
                if merged and start <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], end)
                else:
                    merged.append([start, end])
            return merged
    """,
    messy="""
        def merge_intervals(intervals):
            s = sorted(intervals)
            r = []
            a = None
            b = None
            for x in s:
                if a is None:
                    a, b = x[0], x[1]
                elif x[0] > b:
                    r.append([a, b])
                    a, b = x[0], x[1]
                else:
                    b = x[1] if x[1] > b else b
            if a is not None:
                r.append([a, b])
            return r
    """,
    slow="""
        def merge_intervals(intervals):
            merged = []
            for start, end in sorted(intervals):
                remaining = []
                for other_start, other_end in merged:
                    if start <= other_end and other_start <= end:
                        start = min(start, other_start)
                        end = max(end, other_end)
                    else:
                        remaining.append([other_start, other_end])
                remaining.append([start, end])
                merged = remaining
            return merged
    """,
    subtle='''
        def merge_intervals(intervals):
            """Merge overlapping intervals in O(n log n) without changing the input."""
            merged = []
            # Sorting by start means only the last merged interval can overlap.
            for start, end in sorted(intervals):
                if merged and start <= merged[-1][1]:
                    # The intervals overlap, so extend the last one.
                    merged[-1][1] = end
                else:
                    merged.append([start, end])
            return merged
    ''',
)

task(
    "longest_unique", "longest_unique",
    "longest_unique(text): return the length of the longest run of consecutive characters with no repeats.",
    "moves the window start backwards",
    [t(["abcabcbb"], 3), t(["bbbbb"], 1)],
    [t(["abba"], 2), t([""], 0), t(["tmmzuxt"], 5)],
    scale("[''.join(chr(0x4E00 + i) for i in range(1500))]", "1500"),
    clean="""
        def longest_unique(text):
            last_seen = {}
            window_start = 0
            longest = 0
            for index, character in enumerate(text):
                window_start = max(window_start, last_seen.get(character, -1) + 1)
                last_seen[character] = index
                longest = max(longest, index - window_start + 1)
            return longest
    """,
    messy="""
        def longest_unique(text):
            d = {}
            l = 0
            m = 0
            for r in range(len(text)):
                c = text[r]
                if c in d:
                    if d[c] >= l:
                        l = d[c] + 1
                d[c] = r
                if r - l + 1 > m:
                    m = r - l + 1
            return m
    """,
    slow="""
        def longest_unique(text):
            longest = 0
            for start in range(len(text)):
                seen = set()
                for character in text[start:]:
                    if character in seen:
                        break
                    seen.add(character)
                longest = max(longest, len(seen))
            return longest
    """,
    subtle='''
        def longest_unique(text):
            """Return the longest run without repeats, using a sliding window in O(n)."""
            last_seen_position = {}
            window_start = 0
            longest_length = 0
            for position, character in enumerate(text):
                if character in last_seen_position:
                    # Jump the window past the previous copy of this character.
                    window_start = last_seen_position[character] + 1
                last_seen_position[character] = position
                longest_length = max(longest_length, position - window_start + 1)
            return longest_length
    ''',
)

task(
    "top_words", "top_words",
    "top_words(words, k): return the k most frequent words, most frequent first. Break ties alphabetically.",
    "breaks ties by first appearance",
    [t([["a", "b", "a"], 1], ["a"]), t([["a", "b", "a"], 2], ["a", "b"])],
    [t([["b", "a"], 2], ["a", "b"]), t([["x"], 5], ["x"]), t([[], 3], [])],
    scale("[[str(i) for i in range(1500)], 1]", "['0']"),
    clean="""
        from collections import Counter

        def top_words(words, k):
            counts = Counter(words)
            ranked = sorted(counts, key=lambda word: (-counts[word], word))
            return ranked[:k]
    """,
    messy="""
        def top_words(words, k):
            d = {}
            for w in words:
                if w in d:
                    d[w] = d[w] + 1
                else:
                    d[w] = 1
            l = []
            for w in d:
                l.append((0 - d[w], w))
            l.sort()
            r = []
            for x in l[0:k]:
                r.append(x[1])
            return r
    """,
    slow="""
        def top_words(words, k):
            counts = {}
            for word in words:
                occurrences = 0
                for other in words:
                    if other == word:
                        occurrences += 1
                counts[word] = occurrences
            return sorted(counts, key=lambda word: (-counts[word], word))[:k]
    """,
    subtle='''
        from collections import Counter

        def top_words(words, k):
            """Return the k most frequent words.

            Counter.most_common already sorts by frequency, so no manual sorting is needed.
            """
            word_frequencies = Counter(words)
            return [word for word, frequency in word_frequencies.most_common(k)]
    ''',
)

task(
    "is_balanced", "is_balanced",
    "is_balanced(text): return True if (), [] and {} are closed in the right order. Ignore other characters.",
    "counts brackets but ignores nesting",
    [t(["()[]{}"], True), t(["(a"], False)],
    [t(["([)]"], False), t([")("], False), t(["{[()]}"], True), t([""], True)],
    scale("['(' * 1500 + ')' * 1500]", "True"),
    clean="""
        def is_balanced(text):
            closing_to_opening = {")": "(", "]": "[", "}": "{"}
            open_brackets = []
            for character in text:
                if character in "([{":
                    open_brackets.append(character)
                elif character in closing_to_opening:
                    if not open_brackets or open_brackets.pop() != closing_to_opening[character]:
                        return False
            return not open_brackets
    """,
    messy="""
        def is_balanced(text):
            s = []
            for c in text:
                if c == "(" or c == "[" or c == "{":
                    s.append(c)
                if c == ")":
                    if len(s) == 0 or s[-1] != "(":
                        return False
                    s.pop()
                if c == "]":
                    if len(s) == 0 or s[-1] != "[":
                        return False
                    s.pop()
                if c == "}":
                    if len(s) == 0 or s[-1] != "{":
                        return False
                    s.pop()
            return len(s) == 0
    """,
    slow="""
        def is_balanced(text):
            brackets = [character for character in text if character in "()[]{}"]
            removed = True
            while removed:
                removed = False
                for index in range(len(brackets) - 1):
                    if brackets[index] + brackets[index + 1] in ("()", "[]", "{}"):
                        del brackets[index:index + 2]
                        removed = True
                        break
            return not brackets
    """,
    subtle='''
        def is_balanced(text):
            """Check bracket balance in a single pass with constant extra memory."""
            opening_for = {")": "(", "]": "[", "}": "{"}
            open_counts = {"(": 0, "[": 0, "{": 0}
            for character in text:
                if character in open_counts:
                    open_counts[character] += 1
                elif character in opening_for:
                    open_counts[opening_for[character]] -= 1
                    # A negative count means something was closed before it was opened.
                    if open_counts[opening_for[character]] < 0:
                        return False
            return all(count == 0 for count in open_counts.values())
    ''',
)

task(
    "window_sums", "window_sums",
    "window_sums(values, size): return the sum of every run of `size` consecutive values. Return [] if size is larger "
    "than the list. Raise ValueError if size is below 1.",
    "returns a partial window when size is larger than the list",
    [t([[1, 2, 3, 4], 2], [3, 5, 7]), t([[5], 1], [5])],
    [t([[1, 2], 3], []), t([[1, 2], 0], raises="ValueError"), t([[1, 2, 3], 3], [6])],
    scale("[list(range(3000)), 1500]", "[sum(range(i, i + 1500)) for i in range(1501)]"),
    clean="""
        def window_sums(values, size):
            if size < 1:
                raise ValueError("size must be at least 1")
            if size > len(values):
                return []
            current = sum(values[:size])
            sums = [current]
            for incoming, outgoing in zip(values[size:], values):
                current += incoming - outgoing
                sums.append(current)
            return sums
    """,
    messy="""
        def window_sums(values, size):
            if size < 1:
                raise ValueError("size must be at least 1")
            p = [0]
            for v in values:
                p.append(p[-1] + v)
            r = []
            i = size
            while i < len(p):
                r.append(p[i] - p[i - size])
                i += 1
            return r
    """,
    slow="""
        def window_sums(values, size):
            if size < 1:
                raise ValueError("size must be at least 1")
            sums = []
            for start in range(len(values) - size + 1):
                total = 0
                for offset in range(size):
                    total += values[start + offset]
                sums.append(total)
            return sums
    """,
    subtle='''
        def window_sums(values, size):
            """Return sliding window sums in O(n) by reusing the previous window."""
            if size < 1:
                raise ValueError("size must be at least 1")
            # Start with the first window, then slide it one step at a time.
            running_total = sum(values[:size])
            window_totals = [running_total]
            for right_edge in range(size, len(values)):
                running_total += values[right_edge] - values[right_edge - size]
                window_totals.append(running_total)
            return window_totals
    ''',
)

task(
    "first_position", "first_position",
    "first_position(sorted_numbers, target): return the index of the first occurrence of target, or -1. "
    "The list is sorted and can be very large.",
    "returns any occurrence, not the first",
    [t([[1, 3, 5], 3], 1), t([[1, 3, 5], 4], -1)],
    [t([[2, 2, 2], 2], 0), t([[], 1], -1), t([[1, 2, 2, 3], 2], 1)],
    scale("[list(range(100000)), 99999]", "99999"),
    budget=5_000,
    clean="""
        from bisect import bisect_left

        def first_position(sorted_numbers, target):
            insertion_point = bisect_left(sorted_numbers, target)
            if insertion_point < len(sorted_numbers) and sorted_numbers[insertion_point] == target:
                return insertion_point
            return -1
    """,
    messy="""
        def first_position(sorted_numbers, target):
            a = 0
            b = len(sorted_numbers) - 1
            r = -1
            while a <= b:
                m = (a + b) // 2
                if sorted_numbers[m] == target:
                    r = m
                    b = m - 1
                elif sorted_numbers[m] < target:
                    a = m + 1
                else:
                    b = m - 1
            return r
    """,
    slow="""
        def first_position(sorted_numbers, target):
            for index, number in enumerate(sorted_numbers):
                if number == target:
                    return index
            return -1
    """,
    subtle='''
        def first_position(sorted_numbers, target):
            """Locate target with binary search in O(log n)."""
            lower_bound = 0
            upper_bound = len(sorted_numbers) - 1
            while lower_bound <= upper_bound:
                middle = (lower_bound + upper_bound) // 2
                if sorted_numbers[middle] == target:
                    return middle  # found it
                if sorted_numbers[middle] < target:
                    lower_bound = middle + 1
                else:
                    upper_bound = middle - 1
            return -1
    ''',
)

task(
    "dedupe", "dedupe",
    "dedupe(items): return the items without duplicates, keeping the order of first appearance.",
    "sorts instead of keeping order",
    [t([[1, 1, 2]], [1, 2]), t([[]], [])],
    [t([[3, 1, 3, 2]], [3, 1, 2]), t([["b", "a", "b"]], ["b", "a"])],
    scale("[list(range(3000))]", "list(range(3000))"),
    clean="""
        def dedupe(items):
            seen = set()
            unique_items = []
            for item in items:
                if item not in seen:
                    seen.add(item)
                    unique_items.append(item)
            return unique_items
    """,
    messy="""
        def dedupe(items):
            d = {}
            for i in range(0, len(items), 1):
                x = items[i]
                if d.get(x) is None:
                    d[x] = True
            l = []
            for k in d.keys():
                l.append(k)
            return l
    """,
    slow="""
        def dedupe(items):
            unique_items = []
            for item in items:
                duplicate = False
                for existing in unique_items:
                    if existing == item:
                        duplicate = True
                        break
                if not duplicate:
                    unique_items.append(item)
            return unique_items
    """,
    subtle='''
        def dedupe(items):
            """Remove duplicates from a list.

            A set removes the duplicates and sorting makes the result predictable.
            """
            unique_values = set(items)
            ordered_values = sorted(unique_values)
            return ordered_values
    ''',
)

task(
    "max_profit", "max_profit",
    "max_profit(prices): return the best profit from buying once and selling later. Return 0 if no trade makes money.",
    "sells before buying",
    [t([[1, 5, 3]], 4), t([[2, 9]], 7)],
    [t([[7, 6, 4, 3, 1]], 0), t([[9, 1, 5]], 4), t([[]], 0)],
    scale("[list(range(3000, 0, -1))]", "0"),
    clean="""
        def max_profit(prices):
            lowest_price = float("inf")
            best_profit = 0
            for price in prices:
                lowest_price = min(lowest_price, price)
                best_profit = max(best_profit, price - lowest_price)
            return best_profit
    """,
    messy="""
        def max_profit(prices):
            if len(prices) == 0:
                return 0
            a = prices[0]
            b = 0
            i = 1
            while i < len(prices):
                p = prices[i]
                if p < a:
                    a = p
                else:
                    if p - a > b:
                        b = p - a
                i = i + 1
            return b
    """,
    slow="""
        def max_profit(prices):
            best_profit = 0
            for buy_day in range(len(prices)):
                for sell_day in range(buy_day + 1, len(prices)):
                    profit = prices[sell_day] - prices[buy_day]
                    if profit > best_profit:
                        best_profit = profit
            return best_profit
    """,
    subtle='''
        def max_profit(prices):
            """Return the best possible profit in O(n)."""
            if not prices:
                return 0
            # The best trade buys at the lowest price and sells at the highest one.
            lowest_price = min(prices)
            highest_price = max(prices)
            return highest_price - lowest_price
    ''',
)

task(
    "apply_payouts", "apply_payouts",
    "apply_payouts(events): each event is [event_id, user, amount]. Events can be delivered more than once with the same "
    "event_id. Return {user: total}, counting each event_id once.",
    "treats two real payouts of the same amount as one",
    [t([[["e1", "asha", 50], ["e1", "asha", 50]]], {"asha": 50}), t([[["e1", "asha", 50], ["e2", "ravi", 20]]], {"asha": 50, "ravi": 20})],
    [t([[["e1", "asha", 50], ["e2", "asha", 50]]], {"asha": 100}), t([[]], {})],
    scale("[[[f'e{i}', 'asha', 1] for i in range(3000)]]", "{'asha': 3000}"),
    clean="""
        def apply_payouts(events):
            processed_ids = set()
            totals = {}
            for event_id, user, amount in events:
                if event_id in processed_ids:
                    continue
                processed_ids.add(event_id)
                totals[user] = totals.get(user, 0) + amount
            return totals
    """,
    messy="""
        def apply_payouts(events):
            d = {}
            for e in events:
                if e[0] not in d:
                    d[e[0]] = e
            r = {}
            for k in d:
                u = d[k][1]
                if u in r:
                    r[u] = r[u] + d[k][2]
                else:
                    r[u] = d[k][2]
            return r
    """,
    slow="""
        def apply_payouts(events):
            totals = {}
            for index, (event_id, user, amount) in enumerate(events):
                already_processed = False
                for earlier in range(index):
                    if events[earlier][0] == event_id:
                        already_processed = True
                        break
                if not already_processed:
                    totals[user] = totals.get(user, 0) + amount
            return totals
    """,
    subtle='''
        def apply_payouts(events):
            """Total the payouts per user, ignoring events that were delivered twice."""
            processed_payouts = set()
            totals_by_user = {}
            for event_id, user, amount in events:
                # A redelivered event has the same user and amount, so skip repeats.
                payout_key = (user, amount)
                if payout_key in processed_payouts:
                    continue
                processed_payouts.add(payout_key)
                totals_by_user[user] = totals_by_user.get(user, 0) + amount
            return totals_by_user
    ''',
)

task(
    "rate_limit", "rate_limit",
    "rate_limit(times, limit, window): times are sorted request times. Return a list of booleans: a request is allowed if "
    "fewer than `limit` allowed requests happened in the last `window` seconds. A request exactly `window` seconds old no "
    "longer counts.",
    "keeps a request that is exactly one window old",
    [t([[0, 1, 2], 2, 10], [True, True, False]), t([[0, 50], 1, 10], [True, True])],
    [t([[0, 10], 1, 10], [True, True]), t([[0, 5, 10], 1, 10], [True, False, True]), t([[], 1, 10], [])],
    scale("[list(range(3000)), 5, 1]", "[True] * 3000"),
    clean="""
        from collections import deque

        def rate_limit(times, limit, window):
            recent_allowed = deque()
            decisions = []
            for now in times:
                while recent_allowed and now - recent_allowed[0] >= window:
                    recent_allowed.popleft()
                allowed = len(recent_allowed) < limit
                if allowed:
                    recent_allowed.append(now)
                decisions.append(allowed)
            return decisions
    """,
    messy="""
        def rate_limit(times, limit, window):
            a = []
            i = 0
            r = []
            for t in times:
                while i < len(a) and not (t - a[i] < window):
                    i += 1
                if len(a) - i < limit:
                    a.append(t)
                    r.append(True)
                else:
                    r.append(False)
            return r
    """,
    slow="""
        def rate_limit(times, limit, window):
            allowed_times = []
            decisions = []
            for now in times:
                recent = 0
                for earlier in allowed_times:
                    if now - earlier < window:
                        recent += 1
                allowed = recent < limit
                if allowed:
                    allowed_times.append(now)
                decisions.append(allowed)
            return decisions
    """,
    subtle='''
        from collections import deque

        def rate_limit(times, limit, window):
            """Sliding window rate limiter with O(1) amortised work per request."""
            allowed_requests = deque()
            decisions = []
            for request_time in times:
                # Drop requests that have left the window.
                while allowed_requests and request_time - allowed_requests[0] > window:
                    allowed_requests.popleft()
                is_allowed = len(allowed_requests) < limit
                if is_allowed:
                    allowed_requests.append(request_time)
                decisions.append(is_allowed)
            return decisions
    ''',
)

task(
    "product_except_self", "product_except_self",
    "product_except_self(numbers): return a list where each position holds the product of all the other numbers. "
    "The input can contain zeros.",
    "returns all zeros when there is exactly one zero",
    [t([[1, 2, 3, 4]], [24, 12, 8, 6]), t([[5, 2]], [2, 5])],
    [t([[0, 4, 2]], [8, 0, 0]), t([[0, 0, 3]], [0, 0, 0]), t([[7]], [1])],
    scale("[[1] * 1500]", "[1] * 1500"),
    clean="""
        def product_except_self(numbers):
            products = []
            product_before = 1
            for number in numbers:
                products.append(product_before)
                product_before *= number
            product_after = 1
            for index in reversed(range(len(numbers))):
                products[index] *= product_after
                product_after *= numbers[index]
            return products
    """,
    messy="""
        def product_except_self(numbers):
            z = 0
            p = 1
            for x in numbers:
                if x == 0:
                    z += 1
                else:
                    p *= x
            r = []
            for x in numbers:
                if z > 1:
                    r.append(0)
                elif z == 1:
                    r.append(p if x == 0 else 0)
                else:
                    r.append(p // x)
            return r
    """,
    slow="""
        def product_except_self(numbers):
            products = []
            for skipped in range(len(numbers)):
                product = 1
                for index in range(len(numbers)):
                    if index != skipped:
                        product *= numbers[index]
                products.append(product)
            return products
    """,
    subtle='''
        def product_except_self(numbers):
            """Return the product of all other numbers in O(n)."""
            total_product = 1
            for number in numbers:
                total_product *= number
            # Guard against division by zero: if the product is zero, so is every entry.
            if total_product == 0:
                return [0] * len(numbers)
            return [total_product // number for number in numbers]
    ''',
)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"version": "v1", "gold_order": GOLD_ORDER, "tasks": TASKS}, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {len(TASKS)} tasks to {OUT}")


if __name__ == "__main__":
    main()
