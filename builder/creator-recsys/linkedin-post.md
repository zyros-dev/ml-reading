# LinkedIn: Spreading the Love

<div class="note">A rewrite in this library's own words, with new drawings, and shorter than the others because the original is a blog post. It is not openly licensed, so its text and figures are not reproduced. Read the original: <a href="https://engineering.linkedin.com/blog/2018/10/linkedin-feed-with-creator-side-optimization" target="_blank">Spreading the Love in the LinkedIn Feed with Creator-Side Optimization</a>, by Bonnie Barrilleaux and Dylan Wang, October 2018.</div>

## The problem: a growing feed that was leaving people out

This post comes before the Feedback Shaping paper. It describes the simple version: a hand-written rule, and the reasoning that led to it.

In 2018 LinkedIn had 567 million members and more than a million posts a day. By the usual measures the feed was thriving. Likes, comments and shares were up by more than half on the year before.

The averages hid the shape of it. In early 2018 the team found that the growth was going to the top 1% of creators, while the number of creators who got no response at all was rising.

That matters because feedback predicts whether people carry on. Members whose posts drew ten or more likes were 17% more likely to post again the following week than members who got none. That's a correlation, but it was enough to worry about: a feed that keeps silencing its smaller voices will eventually run short of posts.

Viewers were losing something too. Posts going viral from strangers were pushing out posts from people they actually knew.

## The cause: a score with nobody speaking for the creator

The old ranker estimated two things for each post: how likely the viewer was to click, like, comment or share, and how much further activity that would set off downstream.

Both favour posts that are already popular. Neither notices who wrote the post, or whether a response would mean anything to them. The ranker was doing what it had been asked to do, and the skew followed from that.

## The change: a third term

The team added the value to the creator of hearing from this viewer.

The term follows one rule: the first few responses are worth a lot, and each one after that is worth less. A post nobody has answered gets a push. A post with thousands of likes gets almost none. Post quality also counts, so this isn't a blanket boost for anything that's being ignored.

{{shift}}

In terms of ranking, this turns an objective with two parts into one with three: what the viewer will do, what that sets off, and what it means to the author. [Feedback Shaping](#feedback-shaping/top) keeps the same structure and replaces the one-size-fits-all rule with an estimate for each person.

## Measuring it: why the usual A/B test goes blind

Suppose you give half of all viewers the new ranking. You can compare viewers with viewers. But every creator's audience is a mixture of the two halves, so every creator gets about the same half-dose. There's no untreated creator to compare with.

{{halfway}}

The team looked at four ways around this.

| Approach | How it works | Verdict |
|---|---|---|
| Boost half the creators | Apply the new term to a random half of authors, then compare them with the rest | Not used, for technical reasons |
| Upstream metrics | Count things viewers do that should help creators | Used for direction, not size |
| Ego clusters | Randomise a member's whole network together, and measure that member | The gold standard, but weak and slow |
| Edge-based bootstrapping | Analyse connections between pairs of people | Suits one-to-one products such as messaging, not a feed |

### Upstream metrics

If you can't measure the creator directly, measure what viewers send them. The team built two such metrics.

- **First likes given** counts the times a viewer was the first to like something, which is the like that matters most to its author.
- **Creator love given** extends the idea by weighing feedback according to how much it should mean to whoever receives it.

These work in an ordinary viewer-split test, which makes them fast and cheap. They have a limit. They tell you whether you're heading the right way, but you can't scale them up into a forecast of how many more creators will come back.

### Ego clusters

For a real answer, the team treated a member's whole network together and watched the member in the middle. This is the same design the later paper uses, and [that write-up has a drawing of it](#feedback-shaping/step-four-measure-both-sides). It's the most trustworthy option, but it has less statistical power and the clusters overlap.

## What happened

- About 8% of all feedback moved from the top 0.1% of creators to the bottom 98%.
- 5% more creators came back to post again.
- Fewer viral posts from outside a viewer's network took the top slots.
- The team described the outcome as a win for viewers as well, who saw more from people they know.

The redistribution takes little from those at the top. A tenth of a percent of creators had so much attention that the part they lost could reach almost everybody else.

## What the team planned next

They listed more signals to bring in: notifications, how long people spend on a post, how fresh it is, how close the viewer and creator are, and how behaviour changes in the long run. The next published step was the per-person estimate in Feedback Shaping.

## The three systems side by side

This comparison is this library's own, not from any of the sources.

| | LinkedIn, 2018 rule | LinkedIn, Feedback Shaping | Kuaishou, DualRec |
|---|---|---|---|
| Where it acts | Extra term in the viewer's ranking | Extra term in the viewer's ranking | A second recommender that picks viewers for each new item, then feeds the normal one |
| Creator value | One decaying curve for everybody | A decaying curve fitted to each member | Weighted predictions of feedback the creator can see |
| Main difficulty | Testing it | Estimating an effect nobody can observe | Finding viewers who will turn up and aren't overloaded |
| How it was tested | Upstream metrics and ego clusters | Viewer tests and ego clusters | Users and creators split together |
| Headline result | +5% creators returning | +4.9% contributors getting a response, over the 2018 rule | +2.9% daily active creators over 21 days |

The results aren't comparable with each other. They measure different things on different products, against different baselines.
