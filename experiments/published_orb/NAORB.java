import java.util.ArrayDeque;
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
 * with three optional parts. It follows the compiled V1.1 trainModel, which
 * differs from the archived source: the binary has no recovery pool. With
 * every part switched off the learner equals the published one; the runners
 * check this on every stream.
 *
 * Parts, given as "key=value;..." (defaults in brackets):
 *   damp=1   scale each training weight k to 1 + (k - 1) * c, where the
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

    @Override
    public void trainModel(Instance inst) {
        nTrained++;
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
            if (rescued) {
                inst = inst.copy();
                inst.setClassValue(1);
                inst.setWeight(inst.weight() * rw);
                nRescued++;
            }
        }

        // From here on as the compiled OO_ORB_Oza.trainModel, except for the weight w.
        updateClassSize(inst);
        double obf = getOBFPredAvg();
        inst.deleteAttributeAt(idxTimestamp);
        for (int i = 0; i < this.ensemble.length; i++) {
            double lambda = calculatePoissonLambda(inst);
            int k = MiscUtils.poisson(lambda, this.classifierRandom);
            if (inst.classValue() == 1 && obf > 0) {
                k *= obf;
            }
            if (inst.classValue() == 0 && obf < -1) {
                k *= -obf;
            }
            double w = k;
            if (damp && k > 0) w = 1.0 + (k - 1.0) * c;
            if (cap > 0) w = Math.min(w, cap);
            if (inst.classValue() == 1) { sumWeightPositive += w; nPositiveTrained++; }
            if (w > 0) {
                Instance weightedInst = (Instance) inst.copy();
                weightedInst.setWeight(inst.weight() * w);
                this.ensemble[i].trainOnInstance(weightedInst);
            }
        }
        if (inst.classValue() == 0) {
            this.idxTr++;
        }
    }
}
