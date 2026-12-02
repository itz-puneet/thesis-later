# Chapter 9: Conclusion and Future Work {#ch:conclusion}

This chapter concludes the report. It summarises the work and its conclusions, discusses the threats to the validity of the results and describes the work that remains.

## 9.1 Conclusions

The thesis deals with the effect of the label noise introduced by the SZZ algorithm on just-in-time software defect prediction. Four studies were carried out on the JIT-Defects4J dataset, which contains 27,319 commits from 21 Apache Java projects and provides reference labels derived from manually validated bug-fixing lines.

In the first study, the labels of six SZZ variants were generated for all projects and compared with the reference labels. The comparison showed that the labels of all variants differ considerably from the reference labels. The precision of the variants is between 18.3% and 27.2%, and their recall is between 26.7% and 64.1%. The errors are of two types whose proportions depend on the variant. The original algorithm, B-SZZ, flags many clean commits, whereas the variants that keep only one candidate commit, L-SZZ and R-SZZ, miss about 70% of the defect-introducing commits. The refined variants reduce the false positives of B-SZZ, but a considerable part of their false negatives is caused by their own filtering rules. The variants agree with each other much more than with the reference labels, which shows that agreement between SZZ variants is not a sign of correct labels.

In the second study, three prediction models were trained on the reference labels and on the labels of each variant and were evaluated in four settings. Random $k$-fold cross-validation overestimates the performance compared with a chronological split, by 0.137 MCC for the random forest model, and scoring a model against its own SZZ training labels overestimates it further, by up to 0.230 MCC. When the online learner ORB, in the implementation published by its authors, is evaluated on the commit stream with verification latency and is scored against the reference labels, training on the labels of AG-SZZ, MA-SZZ, R-SZZ or RA-SZZ costs 0.054 to 0.062 MCC, compared with an MCC of 0.069 for the model trained on the reference labels. The loss with L-SZZ is smaller, and with B-SZZ there is none.

In the third study, the cause was examined by changing the labels of ORB in a controlled way. ORB weights each defect label according to how many such labels it receives and how often it predicts the defect class, not according to whether the label is correct, so it compensates for scarce defect labels. For this learner, the loss of genuine defect labels is the costly error: per flipped label, noise consisting mainly of false negatives reduces the MCC four to six times as fast as noise consisting mainly of false positives. Removing all false positives of B-SZZ with the help of the reference labels does not raise the MCC and lowers the G-mean, and restoring its false negatives has no effect. Verification latency lowers the performance and makes the learner less sensitive to the quality of its labels.

In the fourth study, a noise-aware version of the published ORB, NA-ORB, was developed. ORB was first tuned to this data with its authors' own grid search. A first version gave the learner log-transformed change metrics and lowered the training weight of labels that the model supports less than usual. It was better than the tuned ORB on SZZ labels, but most of its gain came from the log transform, which helps on clean labels as much as on SZZ labels and shrinks as injected noise grows. An analysis on the tuning projects showed that the wrong SZZ labels cannot be told apart from the correct ones by any property examined, and that the noise harms an online learner mainly by adding variance: an online model whose parameters are averaged over all labels loses little when trained on SZZ labels. NA-ORB therefore smooths each label with the labels of the 30 most similar recent commits, with a strength equal to the noise share of the label source, which is zero for clean labels. In a test whose hypotheses were fixed before it was run, NA-ORB was better than the tuned ORB on SZZ labels in both MCC (0.095 against 0.028, 17 of 18 projects) and G-mean (0.508 against 0.419, all 18 projects). Against the same learner without the smoothing, the G-mean rose by 0.026 (16 of 18 projects) but the gain in MCC (0.009) was not significant, and a fixed amount of smoothing gained almost as much on clean labels. Under injected random noise the smoothing raised both measures at every noise level, by about 0.019 MCC and 0.027 G-mean, but under noise that follows the commit size, as SZZ noise does, it added little. In the mean, NA-ORB reduces the cost of the label noise from 0.052 MCC for the tuned ORB to 0.029.

Taken together, the results show that the performance values obtained with the common experimental procedure are much higher than the values obtained under realistic conditions, and that the larger part of this difference is due to the evaluation procedure. The label noise nevertheless costs most of the performance that the online learner can achieve for four of the six variants. For this learner the costly part of the noise is the loss of genuine defect labels rather than the wrong ones. Since the wrong labels cannot be recognised individually, a noise-aware learner has to work on the labels as a whole; averaging them over similar commits helps reliably under random noise and raises the G-mean on SZZ labels, but on the real SZZ labels its gain in MCC is small, and better labels still give a better model.

All four research questions have thus been answered, and the three objectives of Chapter 3 have been achieved. Table 9.1 summarises the answers.

::: {#tab:answers}
|  | Answer |
|:-------|:-------------------------------------------------------------------------------------|
| RQ1 | The labels of all six variants differ strongly from the reference labels (precision 0.18 to 0.27, recall 0.27 to 0.64). The noise is class-conditional and depends on the variant, and the variants agree with each other far more than with the reference. |
| RQ2 | Random cross-validation and scoring against the training labels raise the measured MCC by 0.137 and by up to 0.230. Under a realistic online evaluation, four SZZ variants cost ORB 0.054 to 0.062 MCC, against 0.069 with the reference labels; B-SZZ costs nothing. |
| RQ3 | ORB weights defect labels by their number and its recent predictions, not by their correctness. For this learner the loss of genuine defect labels is the costly error; removing B-SZZ's false positives does not help. Verification latency reduces the sensitivity to label quality. |
| RQ4 | In part. NA-ORB is better than the tuned published ORB on SZZ labels in both MCC (0.095 against 0.028) and G-mean (0.508 against 0.419) and not worse on clean labels. Most of this gain comes from the log transform, which is not specific to noise. Its noise-handling part, label smoothing scaled by the noise share, raises the G-mean on SZZ labels and both measures under injected random noise, but its MCC gain on real SZZ labels is not significant. |

: Table 9.1: Summary of the answers to the research questions.
:::

## 9.2 Threats to Validity {#sec:threats}

### 9.2.1 Construct validity

The most important threat concerns the reference labels. They were obtained by applying blame to manually validated bug-fixing lines and are not a manual judgement about each commit. Errors of the blame step are shared by the reference labels and the SZZ labels and are not detected. The measured noise is therefore a lower bound. In addition, the set of bug-fixing commits given to the SZZ variants was taken from the FIX metric of the dataset and may not be identical to the set from which the reference labels were derived. A part of the disagreement between SZZ and the reference, in particular a part of the false negatives of B-SZZ, may be due to this difference and not to the algorithm.

A second threat concerns the arrival times of the labels. The dataset does not provide the link between a defect-introducing commit and its fix, so the arrival times of the reference labels were taken from the SZZ mappings. For 32.2% of the reference defect-introducing commits no arrival time is available. The check with imputed arrival times (Section 6.2.4) did not change the conclusions, but the arrival times that are available may themselves contain errors. All results of the prequential setting are affected by this.

A third point is the summary of the prequential measures. Neither the terminal nor the time-averaged value is an established standard for MCC. Both were reported, and the conclusions were checked for different fading factors. The check on the datasets of Cabral et al. uses their SZZ labels for scoring, because no reference labels exist for them, so it measures agreement with SZZ and not with the true defects.

### 9.2.2 Internal validity

The batch models are implementations configured for this work. The random forest model follows the design of JITLine but uses only the change metrics. ORB is the compiled release of its authors, run unchanged through an adapter that delivers the labels; the adapter bypasses only the release's own waiting queue, so that a label is not delayed twice. Run with its authors' own evaluation program and settings on their datasets, the release gives G-mean values about 0.02 below those reported in their paper on nine of ten datasets, with the same ordering of the datasets; the cause could not be established from the published material. NA-ORB is a subclass of the release that gives exactly the release's predictions when its parts are switched off, which was checked on every stream.

The hyperparameters of the batch models were not tuned for each label source. The settings of ORB (tuned) and of NA-ORB, and the noise rates that set the smoothing strength of NA-ORB, were chosen or estimated on three projects that were not used for reporting. Three projects are a weak basis for such choices: the gain of the smoothing on them was larger than on the test projects. To reduce the risk of errors in the data processing, the consistency of the labels used for training with the labels analysed in the first study is checked automatically before the experiments are run.

### 9.2.3 External validity

The study uses 21 projects that are all written in Java and belong to the Apache Software Foundation, sixteen of them to the Apache Commons family. The results may not hold for projects in other languages, for industrial projects or for much larger projects. The restriction to this dataset is due to the need for reference labels at the level of commits, which are not available for other JIT-SDP datasets. The dataset excludes changes that only delete code, so defects introduced in this way are not covered. Only the fourteen change metrics were used as features.

The mechanism identified in Chapter 7 concerns learners whose training weights depend on the class proportions and their recent predictions. Both versions of NA-ORB were tested on the same 18 projects, which had been used earlier in this work, although their settings were selected elsewhere; their performance on new projects with reference labels is not known.

### 9.2.4 Conclusion validity

The statistical unit is the project, and there are 21 projects, or 18 in Chapter 8. Differences below about 0.03 MCC cannot be detected reliably with this number. Non-significant results in this report should therefore not be read as evidence that there is no effect, except where a test of equivalence was made.

The analyses of Chapters 6 and 7 were exploratory. The comparisons and their grouping into families were decided while the results were examined. To account for this, the correction for multiple comparisons was applied over all tests of each study, and the main conclusions rest on the results that remain significant after this correction. The tests of both versions of NA-ORB were fixed before they were run, and the analyses decided afterwards are reported as exploratory. The gain in MCC of the noise-handling part on real SZZ labels (about 0.015 in the mean) is below the size that 18 projects can detect reliably, so its non-significant test does not show that the part has no effect. All means are unweighted over the projects, which differ in size. The check without the small projects showed that the main results of Chapter 6 do not depend on them.

## 9.3 Future Work {#sec:future}

The four research questions have been answered on the projects of JIT-Defects4J. The following work remains.

**Evaluation on new projects.** NA-ORB has been tested with reference labels only on projects that were used earlier in this work. It should be tested on further projects with reference labels at the level of commits, if such labels can be obtained, with the registered tests repeated without any change to the model.

**Noise rates for each project.** NA-ORB sets its smoothing strength from noise rates estimated once on three projects, although the rates differ widely between projects. Estimating the noise of a label source for each project without its reference labels, for example from a small sample of commits whose labels are checked by hand, could make the smoothing fit each project.

**Noise that follows the commit.** Smoothing averages the labels of similar commits and therefore cannot remove errors that similar commits share, such as the dependence of SZZ errors on commit size. Methods that model how the error rates depend on the commit, and that supply the learner with the defect labels SZZ misses, since missing labels are the costly error for this learner, remain to be developed.

**The gap to the published results.** The release of ORB gives values slightly below those in its paper. The cause could be clarified with the authors.

**Further directions.** The analysis could be repeated with effort-aware performance measures, which take the cost of inspecting a commit into account, and with other online learners. The label quality analysis could be extended to other projects if suitable reference labels become available.

The remaining stages of the thesis will be used for this work and for writing the thesis.


# References

[1] T. Hall, S. Beecham, D. Bowes, D. Gray, and S. Counsell, "A systematic literature review on fault prediction performance in software engineering," *IEEE Transactions on Software Engineering*, vol. 38, no. 6, pp. 1276--1304, 2012.

[2] S. S. Rathore and S. Kumar, "A study on software fault prediction techniques," *Artificial Intelligence Review*, vol. 51, no. 2, pp. 255--327, 2019.

[3] Y. Kamei, E. Shihab, B. Adams, A. E. Hassan, A. Mockus, A. Sinha, and N. Ubayashi, "A large-scale empirical study of just-in-time quality assurance," *IEEE Transactions on Software Engineering*, vol. 39, no. 6, pp. 757--773, 2013.

[4] A. Mockus and D. M. Weiss, "Predicting risk of software changes," *Bell Labs Technical Journal*, vol. 5, no. 2, pp. 169--180, 2000.

[5] S. Kim, E. J. Whitehead, Jr., and Y. Zhang, "Classifying software changes: Clean or buggy?" *IEEE Transactions on Software Engineering*, vol. 34, no. 2, pp. 181--196, 2008.

[6] J. Śliwerski, T. Zimmermann, and A. Zeller, "When do changes induce fixes?" in *Proceedings of the International Workshop on Mining Software Repositories (MSR)*, 2005, pp. 1--5.

[7] S. Herbold, A. Trautsch, B. Ledel, *et al.*, "A fine-grained data set and analysis of tangling in bug fixing commits," *Empirical Software Engineering*, vol. 27, no. 6, article 125, 2022.

[8] D. A. da Costa, S. McIntosh, W. Shang, U. Kulesza, R. Coelho, and A. E. Hassan, "A framework for evaluating the results of the SZZ approach for identifying bug-introducing changes," *IEEE Transactions on Software Engineering*, vol. 43, no. 7, pp. 641--657, 2017.

[9] G. Rosa, L. Pascarella, S. Scalabrino, R. Tufano, G. Bavota, M. Lanza, and R. Oliveto, "Evaluating SZZ implementations through a developer-informed oracle," in *Proceedings of the 43rd IEEE/ACM International Conference on Software Engineering (ICSE)*, 2021.

[10] D. Falessi, J. Huang, L. Narayana, J. F. Thai, and B. Turhan, "On the need of preserving order of data when validating within-project defect classifiers," *Empirical Software Engineering*, vol. 25, pp. 4805--4830, 2020.

[11] M. Tan, L. Tan, S. Dara, and C. Mayeux, "Online defect prediction for imbalanced data," in *Proceedings of the 37th International Conference on Software Engineering (ICSE)*, vol. 2, 2015, pp. 99--108.

[12] G. G. Cabral, L. L. Minku, E. Shihab, and S. Mujahid, "Class imbalance evolution and verification latency in just-in-time software defect prediction," in *Proceedings of the 41st International Conference on Software Engineering (ICSE)*, 2019, pp. 666--676.

[13] Y. Zhao, K. Damevski, and H. Chen, "A systematic survey of just-in-time software defect prediction," *ACM Computing Surveys*, vol. 55, no. 10, pp. 1--35, 2023.

[14] S. McIntosh and Y. Kamei, "Are fix-inducing changes a moving target? A longitudinal case study of just-in-time defect prediction," *IEEE Transactions on Software Engineering*, vol. 44, no. 5, pp. 412--428, 2018.

[15] T. Hoang, H. K. Dam, Y. Kamei, D. Lo, and N. Ubayashi, "DeepJIT: An end-to-end deep learning framework for just-in-time defect prediction," in *Proceedings of the 16th International Conference on Mining Software Repositories (MSR)*, 2019.

[16] T. Hoang, H. J. Kang, D. Lo, and J. Lawall, "CC2Vec: Distributed representations of code changes," in *Proceedings of the 42nd International Conference on Software Engineering (ICSE)*, 2020.

[17] Z. Zeng, Y. Zhang, H. Zhang, and L. Zhang, "Deep just-in-time defect prediction: How far are we?" in *Proceedings of the 30th ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA)*, 2021.

[18] C. Pornprasit and C. Tantithamthavorn, "JITLine: A simpler, better, faster, finer-grained just-in-time defect prediction," in *Proceedings of the 18th International Conference on Mining Software Repositories (MSR)*, 2021, pp. 369--379.

[19] Y. Yang, Y. Zhou, J. Liu, Y. Zhao, H. Lu, L. Xu, B. Xu, and H. Leung, "Effort-aware just-in-time defect prediction: Simple unsupervised models could be better than supervised models," in *Proceedings of the 24th ACM SIGSOFT International Symposium on Foundations of Software Engineering (FSE)*, 2016, pp. 157--168.

[20] G. Rodrı́guez-Pérez, G. Robles, A. Serebrenik, A. Zaidman, D. M. Germán, and J. M. González-Barahona, "How bugs are born: A model to identify how bugs are introduced in software components," *Empirical Software Engineering*, vol. 25, pp. 1294--1340, 2020.

[21] S. Kim, T. Zimmermann, K. Pan, and E. J. Whitehead, Jr., "Automatic identification of bug-introducing changes," in *Proceedings of the 21st IEEE/ACM International Conference on Automated Software Engineering (ASE)*, 2006, pp. 81--90.

[22] S. Davies, M. Roper, and M. Wood, "Comparing text-based and dependence-based approaches for determining the origins of bugs," *Journal of Software: Evolution and Process*, vol. 26, no. 1, pp. 107--139, 2014.

[23] E. C. Neto, D. A. da Costa, and U. Kulesza, "The impact of refactoring changes on the SZZ algorithm: An empirical study," in *Proceedings of the 25th IEEE International Conference on Software Analysis, Evolution and Reengineering (SANER)*, 2018, pp. 380--390.

[24] G. Rodrı́guez-Pérez, G. Robles, and J. M. González-Barahona, "Reproducibility and credibility in empirical software engineering: A case study based on a systematic literature review of the use of the SZZ algorithm," *Information and Software Technology*, vol. 99, pp. 164--176, 2018.

[25] G. Rosa, L. Pascarella, S. Scalabrino, R. Tufano, G. Bavota, M. Lanza, and R. Oliveto, "A comprehensive evaluation of SZZ variants through a developer-informed oracle," *Journal of Systems and Software*, vol. 202, article 111729, 2023.

[26] K. Herzig and A. Zeller, "The impact of tangled code changes," in *Proceedings of the 10th Working Conference on Mining Software Repositories (MSR)*, 2013, pp. 121--130.

[27] S. Kim, H. Zhang, R. Wu, and L. Gong, "Dealing with noise in defect prediction," in *Proceedings of the 33rd International Conference on Software Engineering (ICSE)*, 2011, pp. 481--490.

[28] C. Tantithamthavorn, S. McIntosh, A. E. Hassan, A. Ihara, and K. Matsumoto, "The impact of mislabelling on the performance and interpretation of defect prediction models," in *Proceedings of the 37th International Conference on Software Engineering (ICSE)*, 2015, pp. 812--823.

[29] Y. Fan, X. Xia, D. A. da Costa, D. Lo, A. E. Hassan, and S. Li, "The impact of changes mislabeled by SZZ on just-in-time defect prediction," *IEEE Transactions on Software Engineering*, vol. 47, no. 8, pp. 1559--1586, 2021.

[30] J. Gama, R. Sebastião, and P. P. Rodrigues, "On evaluating stream learning algorithms," *Machine Learning*, vol. 90, no. 3, pp. 317--346, 2013.

[31] G. G. Cabral and L. L. Minku, "Towards reliable online just-in-time software defect prediction," *IEEE Transactions on Software Engineering*, vol. 49, no. 3, pp. 1342--1358, 2023.

[32] S. Tabassum, L. L. Minku, D. Feng, G. G. Cabral, and L. Song, "An investigation of cross-project learning in online just-in-time software defect prediction," in *Proceedings of the 42nd International Conference on Software Engineering (ICSE)*, 2020, pp. 554--565.

[33] J. Yao and M. Shepperd, "Assessing software defection prediction performance: Why using the Matthews correlation coefficient matters," in *Proceedings of the 24th International Conference on Evaluation and Assessment in Software Engineering (EASE)*, 2020, pp. 120--129.

[34] B. W. Matthews, "Comparison of the predicted and observed secondary structure of T4 phage lysozyme," *Biochimica et Biophysica Acta (BBA) -- Protein Structure*, vol. 405, no. 2, pp. 442--451, 1975.

[35] D. Chicco and G. Jurman, "The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation," *BMC Genomics*, vol. 21, article 6, 2020.

[36] J. Cohen, "A coefficient of agreement for nominal scales," *Educational and Psychological Measurement*, vol. 20, no. 1, pp. 37--46, 1960.

[37] J. R. Landis and G. G. Koch, "The measurement of observer agreement for categorical data," *Biometrics*, vol. 33, no. 1, pp. 159--174, 1977.

[38] N. C. Oza and S. Russell, "Online bagging and boosting," in *Proceedings of the 8th International Workshop on Artificial Intelligence and Statistics (AISTATS)*, 2001, pp. 229--236.

[39] S. Wang, L. L. Minku, and X. Yao, "Resampling-based ensemble methods for online class imbalance learning," *IEEE Transactions on Knowledge and Data Engineering*, vol. 27, no. 5, pp. 1356--1368, 2015.

[40] N. Natarajan, I. S. Dhillon, P. Ravikumar, and A. Tewari, "Learning with noisy labels," in *Advances in Neural Information Processing Systems (NIPS)*, 2013.

[41] B. Han, Q. Yao, X. Yu, G. Niu, M. Xu, W. Hu, I. Tsang, and M. Sugiyama, "Co-teaching: Robust training of deep neural networks with extremely noisy labels," in *Advances in Neural Information Processing Systems (NeurIPS)*, 2018.

[42] C. G. Northcutt, L. Jiang, and I. L. Chuang, "Confident learning: Estimating uncertainty in dataset labels," *Journal of Artificial Intelligence Research*, vol. 70, pp. 1373--1411, 2021.

[43] H. Keshavarz and M. Nagappan, "ApacheJIT: A large dataset for just-in-time defect prediction," in *Proceedings of the 19th International Conference on Mining Software Repositories (MSR)*, 2022.

[44] P. Mahbub, O. Shuvo, and M. M. Rahman, "Defectors: A large, diverse Python dataset for defect prediction," in *Proceedings of the 20th International Conference on Mining Software Repositories (MSR)*, 2023.

[45] C. Ni, W. Wang, K. Yang, X. Xia, K. Liu, and D. Lo, "The best of both worlds: Integrating semantic features with expert features for defect prediction and localization," in *Proceedings of the 30th ACM Joint European Software Engineering Conference and Symposium on the Foundations of Software Engineering (ESEC/FSE)*, 2022, pp. 672--683.

[46] L. Breiman, "Random forests," *Machine Learning*, vol. 45, no. 1, pp. 5--32, 2001.

[47] N. V. Chawla, K. W. Bowyer, L. O. Hall, and W. P. Kegelmeyer, "SMOTE: Synthetic minority over-sampling technique," *Journal of Artificial Intelligence Research*, vol. 16, pp. 321--357, 2002.

[48] F. Wilcoxon, "Individual comparisons by ranking methods," *Biometrics Bulletin*, vol. 1, no. 6, pp. 80--83, 1945.

[49] J. L. Hodges and E. L. Lehmann, "Estimates of location based on rank tests," *The Annals of Mathematical Statistics*, vol. 34, no. 2, pp. 598--611, 1963.

[50] B. Efron, "Bootstrap methods: Another look at the jackknife," *The Annals of Statistics*, vol. 7, no. 1, pp. 1--26, 1979.

[51] S. Holm, "A simple sequentially rejective multiple test procedure," *Scandinavian Journal of Statistics*, vol. 6, no. 2, pp. 65--70, 1979.

[52] D. J. Schuirmann, "A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability," *Journal of Pharmacokinetics and Biopharmaceutics*, vol. 15, no. 6, pp. 657--680, 1987.

[53] A. Bifet, G. Holmes, R. Kirkby, and B. Pfahringer, "MOA: Massive online analysis," *Journal of Machine Learning Research*, vol. 11, pp. 1601--1604, 2010.

[54] P. Domingos and G. Hulten, "Mining high-speed data streams," in *Proceedings of the 6th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD)*, 2000, pp. 71--80.

[55] B. T. Polyak and A. B. Juditsky, "Acceleration of stochastic approximation by averaging," *SIAM Journal on Control and Optimization*, vol. 30, no. 4, pp. 838--855, 1992.

[56] S. Reed, H. Lee, D. Anguelov, C. Szegedy, D. Erhan, and A. Rabinovich, "Training deep neural networks on noisy labels with bootstrapping," in *International Conference on Learning Representations (ICLR), Workshop Track*, 2015.

[57] A. Ghosh, N. Manwani, and P. S. Sastry, "On the robustness of decision tree learning under label noise," in *Advances in Knowledge Discovery and Data Mining (PAKDD)*, Lecture Notes in Computer Science, vol. 10234. Springer, 2017.
