# Chapter 4: Dataset and Data Collection {#ch:data}

This chapter describes the dataset used in the study. It first states the requirements that the dataset has to satisfy and then describes the JIT-Defects4J dataset, the projects it contains, the reference labels and the change metrics. It then explains how the labels of the six SZZ variants were generated and how the arrival time of each label was obtained.

## 4.1 Requirements

The research questions place several requirements on the dataset.

- A label must be available for every commit of a project, including the clean commits, because JIT-SDP models are trained and tested on the complete commit history.

- The labels must not have been produced by the SZZ variant that is being evaluated. Otherwise the errors of that variant cannot be observed.

- The change metrics of the commits must be available, so that prediction models can be trained.

- The repositories of the projects must be accessible, because the SZZ variants have to be executed on them and the dates of the bug-fixing commits are needed for simulating verification latency.

- The dataset should contain several projects, so that the comparisons can be tested statistically across projects.

Most JIT-SDP datasets do not satisfy the second requirement. ApacheJIT \[43\], which contains 106,674 commits, and Defectors \[44\] are much larger than the dataset used here, but their labels were generated with SZZ. The developer-informed oracle of Rosa et al. \[9\] does not satisfy the first requirement, since it contains no clean commits. The JIT-Defects4J dataset satisfies all five requirements and was therefore selected.

## 4.2 The JIT-Defects4J Dataset

JIT-Defects4J was published by Ni et al. \[45\] together with their JIT-Fine approach. It was built from LLTC4J, the dataset of Herbold et al. \[7\], in which the changed lines of bug-fixing commits were labelled manually. JIT-Defects4J contains 27,319 commits from 21 open-source Java projects of the Apache Software Foundation. For every commit it provides the fourteen change metrics of Kamei et al. and a label that indicates whether the commit introduced a defect. The dataset was used as it was published. No project was added or removed, so the selection of projects could not be influenced by the results of this study.

## 4.3 Subject Projects

Table 4.1 lists the 21 projects. Sixteen of them are libraries of the Apache Commons family. The other five are a dependency manager (ant-ivy), a graph processing system (giraph), a data persistence framework (gora), a natural language processing toolkit (opennlp) and a columnar storage format (parquet-mr). The commits were made between 2001 and 2019. The length of the covered history of a project varies from about 6 years (parquet-mr) to about 18 years (commons-dbcp).

::: {#tab:projects}
+:----------------------+:----------:+--------:+-----------:+----------:+----------:+
| Project               | Period     | Commits | Bug-fixing | Defect-introducing    |
+-----------------------+------------+---------+------------+-----------+-----------+
|                       |            |         | commits    | Number    | \%        |
+-----------------------+------------+---------+------------+-----------+-----------+
| ant-ivy               | 2005--2018 | 1,771   | 761        | 332       | 18.7      |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-bcel          | 2001--2019 | 825     | 134        | 60        | 7.3       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-beanutils     | 2001--2018 | 611     | 197        | 37        | 6.1       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-codec         | 2003--2018 | 761     | 122        | 36        | 4.7       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-collections   | 2001--2018 | 1,823   | 360        | 50        | 2.7       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-compress      | 2003--2018 | 1,630   | 175        | 178       | 10.9      |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-configuration | 2003--2018 | 1,838   | 358        | 155       | 8.4       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-dbcp          | 2001--2019 | 1,037   | 348        | 58        | 5.6       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-digester      | 2001--2017 | 1,079   | 221        | 19        | 1.8       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-io            | 2002--2018 | 1,142   | 224        | 73        | 6.4       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-jcs           | 2002--2018 | 831     | 237        | 88        | 10.6      |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-lang          | 2002--2018 | 2,969   | 491        | 146       | 4.9       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-math          | 2003--2018 | 4,026   | 758        | 335       | 8.3       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-net           | 2002--2018 | 1,121   | 197        | 117       | 10.4      |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-scxml         | 2005--2018 | 544     | 55         | 47        | 8.6       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-validator     | 2002--2018 | 598     | 120        | 36        | 6.0       |
+-----------------------+------------+---------+------------+-----------+-----------+
| commons-vfs           | 2002--2018 | 1,110   | 201        | 114       | 10.3      |
+-----------------------+------------+---------+------------+-----------+-----------+
| giraph                | 2010--2018 | 844     | 118        | 163       | 19.3      |
+-----------------------+------------+---------+------------+-----------+-----------+
| gora                  | 2010--2019 | 553     | 85         | 39        | 7.1       |
+-----------------------+------------+---------+------------+-----------+-----------+
| opennlp               | 2010--2018 | 1,086   | 83         | 91        | 8.4       |
+-----------------------+------------+---------+------------+-----------+-----------+
| parquet-mr            | 2012--2018 | 1,120   | 208        | 158       | 14.1      |
+-----------------------+------------+---------+------------+-----------+-----------+
| Total                 |            | 27,319  | 5,453      | 2,332     | 8.54      |
+-----------------------+------------+---------+------------+-----------+-----------+

: Table 4.1: Projects of the JIT-Defects4J dataset. The last two columns give the number and the percentage of defect-introducing commits according to the reference labels.
:::

In total, 5,453 commits (20.0%) are marked as bug-fixing and 2,332 commits (8.54%) are defect-introducing according to the reference labels. The projects differ considerably in size and in the proportion of defect-introducing commits, as can be seen in Figure 4.1. The smallest project has 544 commits and the largest has 4,026. The number of defect-introducing commits ranges from 19 in commons-digester to 335 in commons-math, and the defect rate ranges from 1.8% to 19.3%. In every project the defect-introducing commits are a clear minority. Because of these differences, all comparisons in this work are made project by project and the results are then summarised over the projects (Section 5.8).

![Figure 4.1: Number of commits and percentage of defect-introducing commits in each project. The dashed line marks the percentage in the whole dataset (8.54%).](fig_projects.png){#fig:projects}

## 4.4 Reference Labels {#sec:reference}

The label provided with JIT-Defects4J is used in this work as the reference against which the SZZ variants and the predictions of the models are assessed. Since all later results depend on this label, its construction is described in detail.

According to the description given by the authors of the dataset \[45\], the labels were obtained in two steps. In the first step, they took the bug-fixing commits of LLTC4J. In LLTC4J every changed line of a bug-fixing commit was labelled by four participants, and a line is regarded as contributing to the bug fix only if at least three of them assigned this label. In the second step, `git blame` was applied to each of these validated lines to find the commit that introduced it. The commits found in this way are the defect-introducing commits. All other commits are considered clean.

To make sure that the labels in the files used for the experiments are indeed these labels, the number of commits and of defect-introducing commits of every project was compared with the numbers reported in the paper. They agree for all 21 projects.

The reference labels are thus the result of the blame operation applied to manually validated bug-fixing lines. They are not a manual judgement about each commit. This has the following consequences for the interpretation of the results.

1.  The reference labels and the SZZ labels differ in the lines from which the tracing starts. SZZ starts from all lines changed in a bug-fixing commit (after the filtering applied by the particular variant), whereas the reference starts only from the lines that were confirmed to be part of the fix. A comparison between the two therefore shows the effect of tangled changes, and of the filters that the variants use to deal with them.

2.  Both use the blame operation to go from a line to a commit. Errors of the blame operation itself, for example when a line was last touched by a cosmetic change, are present in both and cannot be detected by comparing them. The amount of noise measured in this work should therefore be regarded as a lower bound of the true amount.

3.  Every commit that is defect-introducing according to the reference can be reached by blame from some line of a bug-fixing commit. When an SZZ variant misses such a commit, the reason cannot be that blame is unable to reach it. The reason must lie in the lines selected or in the filtering of the candidates. This fact is used in Section 6.1.4.

4.  The authors of the dataset excluded changes that do not add any line. Defects that are introduced only by deleting code are therefore not represented.

In the rest of this report the term *reference labels* is used for these labels. The term "ground truth" is avoided, because the labels are more reliable than SZZ labels with respect to tangling but are not free of error.

## 4.5 Change Metrics {#sec:features}

Each commit is described by the fourteen change metrics proposed by Kamei et al. \[3\]. They are listed in Table 4.2. The metrics of the diffusion group measure how widely a change is spread over the code base, since changes that touch many parts are more difficult to understand. The size group measures how much code was changed. The purpose group contains a single metric which indicates whether the change is a bug fix, since bug fixes are known to introduce new defects more often than other changes. The history group describes how the modified files were changed in the past, and the experience group describes how familiar the developer is with the project and with the modified subsystem.

::: {#tab:metrics}
| Group | Metric | Description |
|:-------------|:-----------|:--------------------------------|
| Diffusion | NS | Number of modified subsystems |
|  | ND | Number of modified directories |
|  | NF | Number of modified files |
|  | Entropy | Distribution of the modified code across the files |
| Size | LA | Lines of code added |
|  | LD | Lines of code deleted |
|  | LT | Lines of code in the files before the change |
| Purpose | FIX | Whether the change is a defect fix |
| History | NDEV | Number of developers that changed the modified files |
|  | AGE | Average time interval between the last and the current change |
|  | NUC | Number of unique changes to the modified files |
| Experience | EXP | Number of changes made by the developer so far |
|  | REXP | Recent experience of the developer (changes weighted by their age) |
|  | SEXP | Experience of the developer on the modified subsystem |

: Table 4.2: The fourteen change metrics used as features \[3\].
:::

The values of the metrics were taken from the dataset as published and were not recomputed. In this way the features are identical for all label sources, and differences between the results obtained with different labels cannot be caused by differences in feature extraction. Several of the metrics have strongly skewed distributions. The transformations applied to them are part of the prediction models and are described in Section 5.3.

## 4.6 Generation of SZZ Labels {#sec:szz-generation}

The six SZZ variants of Table 2.1 were executed with PySZZ (version 2), the implementation released by Rosa et al. \[25\]. An existing implementation was preferred over writing a new one, because it has been used in earlier studies and its behaviour is documented. The configuration files supplied with the tool were used for each variant, with the following settings.

- The filter that removes candidate commits made after the bug report date was switched off for all variants, because the dataset does not contain the dates of the bug reports.

- For all variants except B-SZZ, commits that modify more than 20 files are ignored during the blame step. This is the default of the tool and is intended to skip very large commits such as mass reformatting.

- MA-SZZ, R-SZZ and L-SZZ use the options of `git blame` that detect lines moved within a file and lines moved or copied from other files changed in the same commit.

- RA-SZZ analyses only Java source files.

The input of the tool is a list of bug-fixing commits. The 5,453 commits of the dataset whose FIX metric is set were used for this purpose. The same list was given to all six variants, so that the differences between the label sets come only from the variants and not from the selection of the bug-fixing commits.

For every bug-fixing commit the tool returns the list of commits that the variant considers defect-introducing. These mappings were stored. A commit was then labelled as defect-introducing by a variant if it appears in the list of at least one bug-fixing commit, and as clean otherwise. The labels were joined with the dataset on the commit identifier. All 27,319 commits of the dataset received a label from each variant. Using the same set of commits for every variant is important, because precision and recall are not comparable between variants when they are computed on different subsets.

## 4.7 Label Sets

Besides the reference label, six further labels were attached to every commit, one for each SZZ variant of Table 2.1. They were generated in this work by running the variants on the repositories of the 21 projects, as described in Section 4.6. Each commit of the dataset therefore has seven binary labels. The data used in the experiments consist of one record per commit with the project name, the commit identifier, the author timestamp, the fourteen metrics, the seven labels and the label arrival times described in Section 4.9.

## 4.8 Data Preparation

The dataset is distributed in three files that correspond to the training, validation and test split used by its authors. These files were merged, since the present work uses its own evaluation settings. Duplicate records were removed on the combination of project and commit identifier. Within each project the commits were sorted by their author timestamp. This order defines the commit stream of the project and is used in all evaluation settings that depend on time.

The repositories of the 21 projects were cloned from GitHub for two purposes: to run the SZZ variants and to obtain the dates of the bug-fixing commits. The outputs of both steps were stored as small derived files, so that the experiments on the prediction models can be repeated without the repositories.

## 4.9 Label Arrival Times {#sec:latency-data}

To evaluate an online learner realistically, it must be known when the label of each commit would have become available. For a defect-introducing commit this is the time at which its defect was fixed, because only then the commit can be identified as the origin of the defect.

The arrival times were obtained as follows. The author date of each of the 5,453 bug-fixing commits was extracted from the repositories. Each SZZ variant produces a mapping from bug-fixing commits to the commits it considers defect-introducing. For a commit flagged by a variant, the arrival time of its label under that variant is the date of the earliest bug-fixing commit that is mapped to it. The verification latency of the commit is the difference between this date and the date of the commit itself.

Table 4.3 summarises the latencies over all commits that are linked to at least one bug-fixing commit, and Figure 4.2 shows their distribution. The distribution is strongly skewed. About one third of the labels arrive within 30 days, but the median is 113 days and one tenth of the labels need more than four years. With the waiting period of 90 days that is commonly used in online JIT-SDP \[12\], 53.0% of the defect labels arrive only after the waiting period has ended. As explained in Section 5.5, these commits are first presented to the learner as clean.

::: {#tab:latency}
| Statistic                             |      Value |
|:------------------------|-------------:|
| Commits linked to a bug-fixing commit |      8,819 |
| Lower quartile of the latency         |     8 days |
| Median latency                        |   113 days |
| Upper quartile of the latency         |   611 days |
| 90th percentile of the latency        | 1,597 days |
| Labels arriving within 30 days        |      35.2% |
| Labels arriving after 90 days         |      53.0% |
| Labels arriving after one year        |      33.1% |
| Labels arriving after three years     |      16.2% |

: Table 4.3: Verification latency of the commits that are linked to a bug-fixing commit.
:::

![Figure 4.2: Distribution of the verification latency. A large part of the labels arrives after the waiting period of 90 days.](fig_latency.png){#fig:latency}

The reference labels need a separate treatment. The published dataset contains the label of each commit but not the link between a defect-introducing commit and the commit that fixed it. The arrival time of a reference label was therefore taken from the SZZ mappings: it is the date of the earliest bug-fixing commit that any of the six variants links to the commit. For 67.8% of the 2,332 defect-introducing commits such a link exists. For the remaining 32.2% no arrival time is available, and in the online evaluation their defect label never arrives.

Table 4.4 gives the latency separately for each label source. The medians of most sources lie between 77 and 110 days. R-SZZ is an exception with a median of only 26 days. This is a consequence of its selection rule, which keeps the most recent candidate commit and therefore prefers commits that are close in time to the fix.

::: {#tab:latency-source}
| Label source | Positive labels | With arrival time | Median latency | After 90 days |
|:--------------|---------------:|----------------:|---------------:|--------------:|
| Reference    |           2,332 |             67.8% |       109 days |         52.8% |
| B-SZZ        |           8,060 |              100% |        94 days |         50.7% |
| AG-SZZ       |           5,876 |              100% |        94 days |         50.5% |
| MA-SZZ       |           6,154 |              100% |       102 days |         51.4% |
| L-SZZ        |           2,287 |              100% |        77 days |         48.9% |
| R-SZZ        |           3,015 |              100% |        26 days |         38.6% |
| RA-SZZ       |           5,553 |              100% |       104 days |         51.7% |

: Table 4.4: Availability of arrival times and latency of the positive labels of each label source.
:::

The fact that the arrival times of the reference labels are derived from the SZZ mappings is a limitation of the study. The reference labels are independent of SZZ with respect to which commits are defect-introducing, but not with respect to when this becomes known. The possible influence of the incomplete coverage is examined in Section 6.2.4, and the limitation is discussed with the other threats to validity in Section 7.5.

## 4.10 Summary

The study uses the JIT-Defects4J dataset with 27,319 commits from 21 Apache Java projects, of which 8.54% are defect-introducing according to reference labels that were derived from manually validated bug-fixing lines. Each commit is described by fourteen change metrics and carries seven labels: the reference label and the labels of six SZZ variants, which were generated in this work with PySZZ. For the online evaluation, the arrival time of each label was reconstructed from the dates of the bug-fixing commits. More than half of the defect labels arrive later than the usual waiting period of 90 days.
