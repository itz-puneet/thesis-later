import java.util.ArrayDeque;
import java.util.Arrays;
import com.yahoo.labs.samoa.instances.Instance;
import moa.classifiers.Classifier;
import moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza;
import moa.core.DoubleVector;
import moa.core.MiscUtils;

/** Noise-aware ORB built on Cabral et al.'s published learner (V1.1).
 *
 * Adapted from OO_ORB_Oza by George G. Cabral and Leandro L. Minku,
 * DOI 10.5281/zenodo.2594681, licensed CC BY-SA 3.0
 * (https://creativecommons.org/licenses/by-sa/3.0/legalcode). This file is
 * distributed under the same licence. Change: trainModel is reimplemented
 * with optional parts. It follows the compiled V1.1 trainModel, which
 * differs from the archived source: the binary has no recovery pool. With
 * every part switched off the learner equals the published one; the runners
 * check this on every stream.
 *
 * Parts, given as "key=value;..." (defaults in brackets):
 *   damp=1   confidence-scaled oversampling (CSO): scale each training
 *            weight k to 1 + (k - 1) * c, where the
 *            confidence c = p_y / mean p_y of the last `win` examples of the
 *            same label, limited to [minc, 1] [0]
 *   damppos=1  damp defect-labelled examples only [0 = both labels]
 *   rescue=1 train a clean-labelled example as defect-inducing, with weight
 *            `rw`, when p_1 >= min(margin * mean p_1 of recent positive
 *            labels, 0.95) [0]
 *   cap=x    upper limit on each training weight [0 = none]
 *   log=1    give the learner sign(x) log(1 + |x|) of the 13 numeric change
 *            metrics instead of the raw values; applied by the driver to every
 *            event before the learner sees it [0]
 *   win, warm, minc, margin, rw   [500, 30, 0.05, 1.25, 0.5]
 *
 * Neighbourhood parts. They use the labels of the `knn` most similar commits
 * among the last `nwin` training examples (Euclidean distance on the 14 inputs,
 * standardised with running means and variances); eta is the share of those
 * neighbours that carry a defect label and `base` the share in the whole
 * window. They act only once the window holds `warm` examples.
 *   knn=k     number of neighbours [0 = no neighbourhood parts]
 *   nwin=W    examples kept for the neighbour search [500]
 *   nconf=1   neighbour confidence in place of (or, with damp=1, times) the
 *             model confidence: eta / base for a defect label and
 *             (1 - eta) / (1 - base) for a clean label, limited to [minc, 1] [0]
 *   smooth=a  train on the soft label q = (1 - a) y + a eta [0]
 *   side=s    which labels are smoothed: 0 both, 1 clean labels only (defect
 *             labels are learned as given), 2 defect labels only [0]
 *   split=1   learn the other label with the example's own weight, so that a
 *             soft label splits the weight the learner gives to the example
 *             between the two classes, instead of using the learner's weight
 *             for the other class [0]
 *   post=1    train on the soft label q = P(true defect | y, eta) under
 *             class-conditional noise with rates rp = P(y = 0 | defect) and
 *             rm = P(y = 1 | clean), where P(defect) is estimated as
 *             (eta - rm) / (1 - rp - rm) [0]
 *   rp, rm    noise rates of the label source [0, 0]
 *   teach=1   use a teacher instead of the neighbours as the estimate eta in
 *             smooth: an online logistic regression on the standardised
 *             inputs, learned from the same labels by stochastic gradient
 *             steps (rate `tlr`, no class weighting, so that it estimates the
 *             probability of a defect label) and predicting with the average
 *             of its parameters over all steps; teach=2 uses the mean of the
 *             teacher and the neighbours [0]
 *   tlr       learning rate of the teacher [0.05]
 * A soft label is used by training every member on both labels: the given
 * label with weight q_y k and the other label with weight (1 - q_y) k', where k
 * and k' are the learner's own oversampled weights for the two labels. The
 * class sizes and the defect-label buffer still follow the given label, so the
 * learner's class balancing is unchanged.
 */
public class NAORB extends WFL_OO_ORB_Oza {
    private static final long serialVersionUID = 1L;

    boolean damp = false, rescue = false, dampPositivesOnly = false;
    public boolean logFeatures = false;
    double cap = 0, minc = 0.05, margin = 1.25, rw = 0.5;
    int win = 500, warm = 30;
    final ArrayDeque<Double>[] window;
    final double[] windowSum = new double[2];
    public long nTrained = 0, nRescued = 0;
    public double sumWeightPositive = 0;
    public long nPositiveTrained = 0;

    int knn = 0, nwin = 500;
    boolean nconf = false, post = false;
    double smooth = 0, rp = 0, rm = 0;
    final ArrayDeque<double[]> nbX = new ArrayDeque<>();
    final ArrayDeque<Integer> nbY = new ArrayDeque<>();
    int nbPositives = 0;
    long nSeen = 0;
    final double[] runMean = new double[14], runM2 = new double[14];
    public long nSoft = 0;
    int teach = 0, side = 0;
    boolean split = false;
    double tlr = 0.05;
    final double[] tw = new double[15], twAvg = new double[15];
    long tSteps = 0;

    @SuppressWarnings("unchecked")
    public NAORB(String spec) {
        super();
        window = new ArrayDeque[]{new ArrayDeque<Double>(), new ArrayDeque<Double>()};
        for (String part : spec.split(";")) {
            if (part.trim().isEmpty()) continue;
            String[] kv = part.split("=");
            double v = Double.parseDouble(kv[1]);
            switch (kv[0].trim()) {
                case "damp": damp = v != 0; break;
                case "rescue": rescue = v != 0; break;
                case "damppos": dampPositivesOnly = v != 0; break;
                case "cap": cap = v; break;
                case "win": win = (int) v; break;
                case "warm": warm = (int) v; break;
                case "minc": minc = v; break;
                case "margin": margin = v; break;
                case "rw": rw = v; break;
                case "log": logFeatures = v != 0; break;
                case "knn": knn = (int) v; break;
                case "nwin": nwin = (int) v; break;
                case "nconf": nconf = v != 0; break;
                case "smooth": smooth = v; break;
                case "post": post = v != 0; break;
                case "rp": rp = v; break;
                case "rm": rm = v; break;
                case "teach": teach = (int) v; break;
                case "side": side = (int) v; break;
                case "split": split = v != 0; break;
                case "tlr": tlr = v; break;
                default: throw new IllegalArgumentException("Unknown part " + kv[0]);
            }
        }
    }

    /** sign(x) log(1 + |x|) of the numeric change metrics (attributes 1 to 13; 0 is FIX). */
    public static void logTransform(Instance inst) {
        for (int j = 1; j < 14; j++) {
            double v = inst.value(j);
            inst.setValue(j, Math.signum(v) * Math.log1p(Math.abs(v)));
        }
    }

    /** Ensemble probability of the defect class, computed as OzaBag votes, without side effects. */
    double defectProbability(Instance inst) {
        Instance x = inst.copy();
        x.deleteAttributeAt(idxTimestamp);
        DoubleVector combined = new DoubleVector();
        for (Classifier member : this.ensemble) {
            DoubleVector vote = new DoubleVector(member.getVotesForInstance(x));
            if (vote.sumOfValues() > 0.0) {
                vote.normalize();
                combined.addValues(vote);
            }
        }
        double total = combined.sumOfValues();
        return total > 0 ? combined.getValue(1) / total : 0.5;
    }

    double windowMean(int y) {
        return window[y].size() >= warm ? windowSum[y] / window[y].size() : Double.NaN;
    }

    /** Confidence of label y; the example is added to its class window afterwards. */
    double confidence(double p1, int y) {
        double py = y == 1 ? p1 : 1.0 - p1;
        double mean = windowMean(y);
        double c = Double.isNaN(mean) ? 1.0 : Math.min(py / Math.max(mean, 1e-6), 1.0);
        window[y].addLast(py);
        windowSum[y] += py;
        if (window[y].size() > win) windowSum[y] -= window[y].removeFirst();
        return Math.max(c, minc);
    }

    /** Estimates used by the neighbourhood parts, computed before the example is learned:
     * est[0] = share of defect labels among the nearest recent examples, est[1] = share in the
     * whole window, est[2] = teacher's probability of a defect label (NaN while warming up or
     * when the part is off). Afterwards the example joins the window and the teacher learns it. */
    double[] labelEstimates(Instance inst) {
        double[] x = new double[14];
        for (int j = 0; j < 14; j++) x[j] = inst.value(j);
        int y = (int) inst.classValue();
        double[] est = {Double.NaN, Double.NaN, Double.NaN};
        double[] sd = new double[14];
        for (int j = 0; j < 14; j++) sd[j] = Math.sqrt(runM2[j] / Math.max(nSeen - 1, 1)) + 1e-9;
        if (knn > 0 && nbX.size() >= warm) {
            double[] dist = new double[nbX.size()];
            int[] lab = new int[nbX.size()];
            int r = 0;
            java.util.Iterator<Integer> yi = nbY.iterator();
            for (double[] z : nbX) {
                double d = 0;
                for (int j = 0; j < 14; j++) { double t = (z[j] - x[j]) / sd[j]; d += t * t; }
                dist[r] = d; lab[r] = yi.next(); r++;
            }
            Integer[] order = new Integer[dist.length];
            for (int i = 0; i < order.length; i++) order[i] = i;
            Arrays.sort(order, (a, b) -> Double.compare(dist[a], dist[b]));
            int k = Math.min(knn, order.length), pos = 0;
            for (int i = 0; i < k; i++) pos += lab[order[i]];
            est[0] = (double) pos / k;
            est[1] = (double) nbPositives / nbY.size();
        }
        if (teach > 0 && nSeen >= warm) {
            // The teacher starts once the running means and variances rest on `warm` examples;
            // inputs use a spread of at least 0.1 and are limited to [-10, 10].
            double[] z = new double[15];
            for (int j = 0; j < 14; j++) z[j] = Math.max(-10, Math.min(10, (x[j] - runMean[j]) / Math.max(sd[j], 0.1)));
            z[14] = 1.0;
            if (tSteps >= warm) est[2] = sigmoid(dot(twAvg, z));
            double p = sigmoid(dot(tw, z));
            for (int j = 0; j < 15; j++) tw[j] -= tlr * ((p - y) * z[j] + 1e-3 * tw[j]);
            tSteps++;
            for (int j = 0; j < 15; j++) twAvg[j] += (tw[j] - twAvg[j]) / tSteps;
        }
        nSeen++;
        for (int j = 0; j < 14; j++) {
            double d = x[j] - runMean[j];
            runMean[j] += d / nSeen;
            runM2[j] += d * (x[j] - runMean[j]);
        }
        if (knn > 0) {
            nbX.addLast(x); nbY.addLast(y); nbPositives += y;
            if (nbX.size() > nwin) { nbX.removeFirst(); nbPositives -= nbY.removeFirst(); }
        }
        return est;
    }

    static double sigmoid(double v) { return 1.0 / (1.0 + Math.exp(-v)); }

    static double dot(double[] a, double[] b) {
        double s = 0;
        for (int i = 0; i < a.length; i++) s += a[i] * b[i];
        return s;
    }

    /** Oversampled weight the published learner gives to one member for label y. */
    int orbWeight(Instance labelled, double obf) {
        double lambda = calculatePoissonLambda(labelled);
        int k = MiscUtils.poisson(lambda, this.classifierRandom);
        if (labelled.classValue() == 1 && obf > 0) {
            k *= obf;
        }
        if (labelled.classValue() == 0 && obf < -1) {
            k *= -obf;
        }
        return k;
    }

    @Override
    public void trainModel(Instance inst) {
        nTrained++;
        int given = (int) inst.classValue();
        double q = given;  // probability that the training label is "defect"
        double nc = 1.0;   // neighbour confidence
        if (knn > 0 || teach > 0) {
            double[] est = labelEstimates(inst);
            double[] base = {est[1]};
            double eta = teach == 0 ? est[0] : teach == 1 ? est[2]
                       : Double.isNaN(est[0]) ? est[2] : Double.isNaN(est[2]) ? est[0] : (est[0] + est[2]) / 2;
            if (!Double.isNaN(eta)) {
                if (nconf && !Double.isNaN(est[0])) {
                    double ratio = given == 1 ? est[0] / Math.max(base[0], 1e-6)
                                              : (1 - est[0]) / Math.max(1 - base[0], 1e-6);
                    nc = Math.max(Math.min(ratio, 1.0), minc);
                }
                if (smooth > 0 && !(side == 1 && given == 1) && !(side == 2 && given == 0))
                    q = (1 - smooth) * given + smooth * eta;
                if (post && rp + rm > 0 && rp + rm < 1) {
                    double pi = Math.min(Math.max((eta - rm) / (1 - rp - rm), 0.01), 0.99);
                    double l1 = given == 1 ? 1 - rp : rp, l0 = given == 1 ? rm : 1 - rm;
                    q = l1 * pi / (l1 * pi + l0 * (1 - pi));
                }
            }
        }
        boolean soft = q != given;
        double c = 1.0;
        if (damp || rescue) {
            double p1 = defectProbability(inst);
            int y = (int) inst.classValue();
            boolean rescued = false;
            if (rescue && y == 0) {
                double m1 = windowMean(1);
                rescued = !Double.isNaN(m1) && p1 >= Math.min(margin * m1, 0.95);
            }
            double conf = confidence(p1, y);
            if (damp && !(dampPositivesOnly && y == 0)) c = conf;
            if (nconf) c *= nc;
            if (rescued) {
                inst = inst.copy();
                inst.setClassValue(1);
                inst.setWeight(inst.weight() * rw);
                nRescued++;
            }
        }

        if (!(damp || rescue) && nconf) c = nc;
        boolean weighted = damp || nconf;

        // From here on as the compiled OO_ORB_Oza.trainModel, except for the weight w
        // and, with a soft label, the second copy with the other label.
        updateClassSize(inst);
        double obf = getOBFPredAvg();
        inst.deleteAttributeAt(idxTimestamp);
        Instance other = null;
        double qGiven = 1.0;
        if (soft) {
            nSoft++;
            other = inst.copy();
            other.setClassValue(1 - (int) inst.classValue());
            qGiven = inst.classValue() == 1 ? q : 1 - q;
        }
        for (int i = 0; i < this.ensemble.length; i++) {
            int k = orbWeight(inst, obf);
            double w = k;
            if (weighted && k > 0) w = 1.0 + (k - 1.0) * c;
            if (cap > 0) w = Math.min(w, cap);
            w *= qGiven;
            if (inst.classValue() == 1) { sumWeightPositive += w; nPositiveTrained++; }
            if (w > 0) {
                Instance weightedInst = (Instance) inst.copy();
                weightedInst.setWeight(inst.weight() * w);
                this.ensemble[i].trainOnInstance(weightedInst);
            }
            if (soft) {
                double wo = (split ? k : orbWeight(other, obf)) * (1 - qGiven);
                if (cap > 0) wo = Math.min(wo, cap);
                if (wo > 0) {
                    Instance weightedOther = (Instance) other.copy();
                    weightedOther.setWeight(other.weight() * wo);
                    this.ensemble[i].trainOnInstance(weightedOther);
                }
            }
        }
        if (inst.classValue() == 0) {
            this.idxTr++;
        }
    }
}
