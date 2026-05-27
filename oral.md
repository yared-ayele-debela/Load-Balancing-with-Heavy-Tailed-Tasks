# Oral Exam Questions and Answers

## 1. What is the goal of this project?

The goal is to evaluate load balancing strategies for 3 identical servers when request service times are heavy-tailed. This means most jobs are short, but a small number become very long stragglers. I compare different dispatching policies using average response time, response-time percentiles, and load distribution.

## 2. What system model did you simulate?

I simulated 3 independent FIFO servers. Requests arrive according to a Poisson process. Each request has a known size parameter `x`, and the dispatcher must assign the request immediately to one server. After assignment, the job waits in that server's queue and is processed in FIFO order.

## 3. How is the service time computed?

The service time is:

```text
service_time = base_service * x * Pareto(alpha)
```

So `x` represents the deterministic request size, while the Pareto multiplier introduces heavy-tailed variability.

## 4. Why did you use a Pareto distribution?

Because Pareto distributions are heavy-tailed. They model situations where most requests are small, but some rare requests are extremely large. This is realistic for systems where straggler tasks dominate tail latency.

## 5. What does the Pareto parameter `alpha` mean?

`alpha` controls the heaviness of the tail. A smaller `alpha`, like `1.1`, means a heavier tail and more extreme stragglers. A larger `alpha`, like `1.8`, produces fewer extreme tasks and more stable performance.

## 6. Which strategies did you evaluate?

I evaluated:

- `random`: chooses a server uniformly at random.
- `round_robin`: sends requests cyclically to servers.
- `jsq`: chooses the server with the fewest pending jobs.
- `power_of_2`: randomly samples two servers and chooses the one with the shorter queue.

## 7. Why is random assignment used as the baseline?

Random assignment is simple and requires no server state. It is a useful baseline because any intelligent policy should perform better than random if server state or request size information is useful.

## 8. Why can round robin perform poorly with heavy-tailed jobs?

Round robin balances the number of jobs, but not the actual work. If one server receives a very large straggler, round robin continues assigning future jobs to that server in turn, so short jobs can get stuck behind long ones.

## 9. Why is `jsq` better than random?

It uses queue length information. If one server already has many pending jobs, new requests are sent elsewhere. This reduces congestion compared with random assignment.

## 10. What is the weakness of `jsq`?

It only counts jobs, not their expected processing time. One server with one huge job may look better than another server with two small jobs, even though the first server may actually be much more loaded.

## 11. What is the idea behind `power_of_2`?

`power_of_2` randomly samples two servers instead of checking all servers. It then compares the two sampled queues and sends the request to the one with fewer pending jobs.

## 12. Why use `power_of_2` instead of full `jsq`?

It is a lower-overhead approximation of JSQ. Full JSQ checks every server, while power of 2 only checks two servers, which can scale better when there are many servers.

## 13. What were the main results?

The queue-aware methods generally improved tail latency compared with random and round robin. `jsq` usually performs best because it has full queue visibility, while `power_of_2` often gets close with less dispatcher work.

## 14. What happened in the low-load scenario?

In the low-load `alpha=1.3` scenario, queue-aware methods reduce unnecessary waiting because they avoid assigning new jobs to already busy queues when another server is available.

## 15. Why is p99 important here?

Because heavy-tailed workloads mainly affect the tail of the response-time distribution. The average can hide rare but very large delays. p99 shows the experience of the slowest 1% of requests, which is critical in performance analysis.

## 16. Why can the median be much smaller than the p99?

Because most jobs are short and finish quickly, so the median stays low. But a few stragglers create very large delays, especially for jobs waiting behind them. That causes p95 and p99 to become much larger than the median.

## 17. What is head-of-line blocking?

Head-of-line blocking happens when short jobs wait behind a very long job in a FIFO queue. Even if the short job itself needs little service time, its response time becomes large because it is blocked by the straggler ahead of it.

## 18. Why does power of 2 help compared with random?

Random assignment may choose a busy server even when an idle or shorter queue exists. Power of 2 reduces that risk by comparing two random choices before assigning the job.

## 19. What is the tradeoff between `jsq` and `power_of_2`?

`jsq` has better information because it checks all servers, but it needs more dispatcher state. `power_of_2` checks only two servers, so it is cheaper and easier to scale, but it can miss the globally shortest queue.

## 20. What does the load distribution plot show?

It shows how much work each server performs under each strategy. Balanced strategies should keep utilization similar across servers. Queue-aware strategies usually balance load better than random assignment.

## 21. Why are heavy-tailed tasks difficult for load balancing?

Because the number of jobs is not enough to represent load. One straggler can dominate a server for a long time. This makes simple policies like random or round robin unreliable for tail latency.

## 22. What does high load change compared with low load?

At high load, queues are longer and stragglers have a stronger effect because more jobs accumulate behind them. Good dispatching matters more because mistakes create larger waiting times.

## 23. What happens when `alpha` decreases from `1.8` to `1.1`?

The tail becomes heavier. Extreme service times become more likely, so response times and p99 values increase significantly. In the results, the `alpha=1.1` scenario has much larger response times than `alpha=1.8`.

## 24. Why did you use the same workload for all strategies?

To make the comparison fair. If each strategy received different random arrivals and service times, differences could be caused by randomness rather than the dispatching policy. Using the same workload isolates the effect of the strategy.

## 25. What is your final conclusion?

The best overall strategy among the selected methods is usually `jsq`, because it has complete queue visibility. `power_of_2` is the practical scalable alternative: it gives much of the benefit of JSQ while checking only two servers per request.
