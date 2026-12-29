# LinkedIn: Feedback Shaping

<div class="note">A rewrite in this library's own words, with new drawings. The paper is not openly licensed, so its text and figures are not reproduced. Read the original: <a href="https://arxiv.org/abs/2106.11312" target="_blank">Feedback Shaping: A Modeling Approach to Nurture Content Creation</a>, by Ye Tu, Chun Lo, Yiping Yuan and Shaunak Chatterjee of LinkedIn, KDD 2019.</div>

## The idea in one page

A social feed has two customers. The viewer wants good posts. The person who wrote the post wants somebody to notice it. Most rankers only model the first, and hope the second takes care of itself.

It doesn't, because attention is lopsided. If the ranker only asks what each viewer is most likely to enjoy, the same few posts win over and over. Everyone else posts, hears nothing, and gradually stops.

LinkedIn's answer is to treat feedback as something the ranker hands out. Every like or comment has a value to the person receiving it, and that value differs a lot from person to person. Someone with four hundred likes barely notices one more. Someone with none may decide whether to post again because of it. If you can estimate that difference, you can put it in the ranking score.

{{loop}}

The paper has three parts, and they are worth keeping separate in your head:

1. **A prediction model**, called pCreate, for how likely someone is to post in the coming week.
2. **A sensitivity estimate** derived from that model: how much that likelihood would rise with one more piece of feedback.
3. **A ranking change** that adds the sensitivity to the feed score, and experiments that measure both sides of the market.

An earlier version at LinkedIn used a simple hand-written rule in place of parts 1 and 2. That version is described in [the next write-up](#linkedin-post/top). This paper's question is whether a learned, per-person estimate beats it.

## Why this is harder than predicting clicks

With a click model, you show an item and see whether it was clicked. The label is right there.

Sensitivity has no label. You see that someone received twelve reactions in a month and then posted. You never see the same person in the same month with thirteen. The quantity you want is the difference between two worlds, and only one of them happened.

There's a second problem. Reactions arrive from many people before the next post, so you can't say which one did the work.

The authors' way through is to model the thing they can observe, which is posting, and then ask the model a what-if question. They borrowed the approach from work on notifications, where the question was how much one extra notification changes the chance of a visit.

This leaves a gap that the authors acknowledge. The model learns a correlation from history. People who get more feedback may also be people who would have posted anyway. The authors point to specially designed randomised experiments as future work, and rely on online tests to show that the estimate is useful in practice.

## Step one: predict who will post

Pick a moment in time. Look back a month to build features, and look forward a week to get the label.

The label is yes or no: did this person post at least once in that week? The authors chose this over counting posts because the count is noisy for prolific people, and very few people are prolific, so little is lost.

The features come in three kinds:

- **Feedback received** in the past month. This is the one they will later turn up by hand.
- **Slow-changing facts** about the member, such as country, language, job title, and how many connections and followers they have.
- **Recent activity**, such as visits, what they read in the feed, and their own likes, comments and shares.

The training data was sampled from a month of activity by around 100 million active members.

### Two models

The first model is logistic regression. Plotting past data showed that posting rises quickly with the first few reactions and then flattens, and that the shape differs between groups of members. A plain logistic curve can't bend that way on its own, so the authors made two adjustments. They cut the feedback count into buckets, so that each range gets its own weight. They also crossed feedback with member features, so that the effect can differ by group.

The second model is gradient boosted trees, using XGBoost. Trees find thresholds and interactions themselves, so it takes the raw count and needs no hand-made crosses.

### How well they predict

Trees win in every group. The margin is small overall and large where it matters most, among people who visit monthly.

| Members | Metric | Logistic | XGBoost | Gain |
|---|---|---|---|---|
| All | AUROC | 0.756 | 0.770 | +1.9% |
| All | AUPRC | 0.690 | 0.709 | +2.6% |
| Daily visitors | AUROC | 0.744 | 0.757 | +1.7% |
| Daily visitors | AUPRC | 0.742 | 0.757 | +2.0% |
| Weekly visitors | AUROC | 0.718 | 0.736 | +2.5% |
| Weekly visitors | AUPRC | 0.557 | 0.584 | +4.8% |
| Monthly visitors | AUROC | 0.751 | 0.790 | +5.2% |
| Monthly visitors | AUPRC | 0.502 | 0.584 | +16.3% |

The paper also reports inactive members, but they make up less than 1% of the data and the authors set them aside as too noisy.

Bear in mind that the online results further down use the logistic model. The tree version was still being tested when the paper was written.

## Step two: turn the prediction into a sensitivity

Take one member. Ask the model for their chance of posting given the feedback they actually got. Raise the feedback a notch, leave everything else alone, and ask again. The difference is their sensitivity.

For people with little history, that difference is jumpy. So instead of using it raw, the authors compute it at each step between feedback buckets, then fit a smooth curve through the results for each member. The curve is an exponential decay, chosen because that is roughly the shape in the data: the first reactions matter most, and each later one matters less.

{{curve}}

The fit is ordinary least squares on the logarithm of the differences, so it's cheap, and it boils each member down to two numbers. One, *b*, sets how high their curve starts. The other, *τ*, sets how fast it falls.

Two numbers per person is also what makes this practical to serve. The heavy modelling runs offline once a day. When the feed is ranked, the system takes a live estimate of how much feedback the creator should expect, plugs it into that person's curve, and reads off what one more reaction is worth.

### Who turns out to be sensitive

Grouping members by how often they visit, monthly visitors are far more responsive than daily or weekly ones. The authors' explanation is that they receive less, so each reaction counts for more.

Grouping by how often people contribute, the most responsive are those who haven't contributed in the past four weeks. Daily, weekly and monthly contributors have similar medians.

Put together, that points to a specific person: someone who still turns up at least once a month and has gone quiet. They are the ones a well-placed comment is most likely to bring back.

The groups also keep their order as feedback increases. The curves fall at slightly different rates but don't change places, so who the person is tells you more than exactly how much feedback they expect.

## Step three: put it in the feed score

The new score is a weighted sum of what the post is worth to the viewer and what showing it is worth to its author.

{{score}}

The creator half is a product, and both parts are needed. A creator may badly need encouragement, but there's no point in showing their post to someone who will scroll past it. The term is large only when this viewer is likely to react **and** this creator would benefit.

The weight *α* sets how much the viewer comes first. The authors narrowed it down with offline simulations and then tuned it with live tests, looking for values that didn't hurt viewers.

Three versions of creator value matter in the paper:

| Version | Creator value | Personal? |
|---|---|---|
| Earlier hand-written rule | Falls off exponentially with expected feedback | No, one curve for everybody |
| Direct estimate | The raw difference between two predictions | Yes, but noisy for quiet members |
| Fitted curve, the one used | Exponential with each member's own *b* and *τ* | Yes, and smooth |

So the old rule already knew that the first reactions matter most. What it couldn't express is that two people with the same amount of feedback may respond to it very differently.

## Step four: measure both sides

### Viewers

This side is an ordinary A/B test. Split viewers at random, change the ranking for one group, and compare.

The hope was to do no harm. The result was slightly better than that: small gains at both settings of *α* that they report.

| Viewer metric | Lower *α* | Higher *α* |
|---|---|---|
| Daily contributors | +0.26% | Neutral |
| Daily public contributors | +0.31% | +0.3% |
| People liking, sharing or commenting in the feed | +0.47% | +0.29% |
| All feed interactions | Neutral | +0.38% |

The authors are careful about this. The gains are small, and the new term also boosts posts that a viewer is likely to react to, which was already part of the viewer score.

### Creators

A normal A/B test can't answer the creator question. What a creator experiences depends on what *other people's* feeds show. Assign a creator to treatment and nothing about their audience changes.

The fix is to randomise small networks. Choose a member, the "ego", and gather their connections, the "alters". Change the ranking for the alters, then measure only the ego. For that one person, it's as if the whole site had switched.

{{ego}}

The price is statistical power. Each cluster uses up many people to produce one data point. Clusters also overlap, so some control members are partly treated, which makes the measured effect smaller than the real one. Only fairly large effects show up at all.

| Creator metric | Old rule against nothing | pCreate against old rule |
|---|---|---|
| Creators who came back, weekly | +5.26% | +3.5%, not significant (p = 0.19) |
| Public contributors who got a response, daily | Not reported | +4.9% |
| Likes, shares and comments, mobile | +4.99% | Neutral |
| Likes, shares and comments, desktop | Neutral | +9.72% |
| Weekly commenters | Neutral | +2.98% |
| Total reshares | Neutral | +12.04% |

Read the columns carefully, because the baselines differ. The first compares the old rule with having no creator term. The second is the extra gain on top of the old rule.

The number you'd most want is the first row, since bringing creators back is the point of the exercise. There the learned model looks better but isn't proven better. The authors put this down to the low power of the test. The firmer wins are that more people got a response, and more people commented and reshared.

## How it runs in production

The system splits cleanly in two. Sensitivity changes slowly, so it can be computed in a daily batch. Ranking has to be fast, so it only looks the numbers up.

{{system}}

Offline, tracking data becomes features on Spark. Those features train the pCreate model and are then scored by it, and each member's sensitivity numbers come out at the end. A regular job pushes them to the online feature store.

Online, the ranker scores each candidate for the viewer as it always did, fetches the author's numbers, combines the two and sorts.

This is a cheap addition to an existing ranker. It needs one more lookup per author and one more term in the sum. There is no new retrieval step and no second recommender, which is the main contrast with [Kuaishou's design](#kuaishou/top).

## What to take from it

- **You can optimise for creators without a creator-facing product.** The only lever is the order of the viewer's feed.
- **Give feedback where it changes behaviour,** which is not the same as giving it to whoever has least. Two equally quiet people can respond very differently.
- **Model something you can observe, then ask it a what-if.** It's a practical route when the effect itself has no label, as long as you test the outcome online.
- **Smooth the estimate when people have little history.** A two-number curve per person beat the raw difference on noise, and was easier to serve.
- **Budget for the experiment.** Measuring creators takes network-level randomisation, and even at LinkedIn's scale the headline metric wasn't conclusive.

The authors list two next steps: separating kinds of feedback, since a comment probably isn't worth the same as a like, and taking account of who it comes from.
