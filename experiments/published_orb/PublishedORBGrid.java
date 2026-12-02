import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import com.yahoo.labs.samoa.instances.Attribute;
import com.yahoo.labs.samoa.instances.DenseInstance;
import com.yahoo.labs.samoa.instances.Instance;
import com.yahoo.labs.samoa.instances.Instances;
import com.yahoo.labs.samoa.instances.InstancesHeader;
import moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza;
import moa.core.Utils;

/** Runs Cabral et al.'s unmodified V1.1 learner for many settings and seeds over one
 * event stream, in one JVM. Each run builds a fresh learner and handles every event
 * exactly as PublishedORBBridge does; the tuning runner checks that the predictions
 * are identical to the bridge's for the default settings.
 *
 * Usage: java PublishedORBGrid configs.txt seed[,seed...] < events
 * configs.txt: one "ws;th;l0;l1;m;n|ensemble|theta[|NAORB parts[|tree options]]" per
 * line; with a fourth field the run uses NAORB with those parts instead of the
 * published learner, and a fifth field replaces the options of the Hoeffding trees
 * (for example "trees.HoeffdingTree -g 1000").
 * Output: one "configIndex,seed,bits,rescued,meanPositiveWeight" line per run,
 * bits = predictions as 0/1.
 */
public class PublishedORBGrid {
    static final String[] NAMES = {"fix", "ns", "nd", "nf", "entropy", "la", "ld", "lt",
                                   "ndev", "age", "nuc", "exp", "rexp", "sexp"};
    static final int[] FEATURE_ORDER = {7, 0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13};

    public static void main(String[] args) throws Exception {
        List<String> configs = Files.readAllLines(Paths.get(args[0]));
        String[] seeds = args[1].split(",");
        ArrayList<Attribute> attrs = new ArrayList<>();
        for (String name : NAMES) {
            attrs.add(name.equals("fix")
                ? new Attribute(name, Arrays.asList("False", "True")) : new Attribute(name));
        }
        attrs.add(new Attribute("class", Arrays.asList("clean", "defective")));
        attrs.add(new Attribute("author_ts"));
        Instances schema = new Instances("thesis", attrs, 0);
        schema.setClassIndex(14);

        List<char[]> ops = new ArrayList<>();
        List<Instance> insts = new ArrayList<>();
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        String line;
        while ((line = in.readLine()) != null) {
            String[] f = line.split(",");
            if (f.length != 18) throw new IllegalArgumentException("Expected 18 fields");
            double[] values = new double[16];
            for (int j = 0; j < 14; j++) values[j] = Double.parseDouble(f[FEATURE_ORDER[j] + 4]);
            values[14] = Double.parseDouble(f[3]);
            values[15] = Double.parseDouble(f[2]);
            Instance inst = new DenseInstance(1.0, values);
            inst.setDataset(schema);
            char op = f[0].charAt(0);
            if (op == 'P' && !Double.isNaN(values[14])) throw new IllegalArgumentException("Prediction label must be missing");
            if (op == 'T' && values[14] != 0 && values[14] != 1) throw new IllegalArgumentException("Invalid label");
            if (op != 'P' && op != 'T') throw new IllegalArgumentException("Invalid event");
            ops.add(new char[]{op});
            insts.add(inst);
        }

        for (int c = 0; c < configs.size(); c++) {
            String[] cfg = configs.get(c).trim().split("\\|");
            for (String seed : seeds) {
                WFL_OO_ORB_Oza model = cfg.length > 3 ? new NAORB(cfg[3]) : new WFL_OO_ORB_Oza();
                model.ensembleSizeOption.setValue(Integer.parseInt(cfg[1]));
                model.theta.setValue(Double.parseDouble(cfg[2]));
                model.paramORB.setValue(cfg[0]);
                if (cfg.length > 4) model.baseLearnerOption.setValueViaCLIString(cfg[4]);
                model.setModelContext(new InstancesHeader(schema));
                model.prepareForUse();
                // This release randomises the seed in prepareForUse; set it afterwards.
                model.setRandomSeed(Integer.parseInt(seed));
                model.resetLearning();
                model.idxTimestamp = 15;
                model.setORBParam();
                StringBuilder bits = new StringBuilder();
                boolean log = model instanceof NAORB && ((NAORB) model).logFeatures;
                for (int e = 0; e < insts.size(); e++) {
                    Instance inst = insts.get(e).copy();
                    if (log) NAORB.logTransform(inst);
                    char op = ops.get(e)[0];
                    if (op == 'P') {
                        double[] votes = model.getVotesForInstance(inst);
                        bits.append(votes.length == 0 ? 0 : Utils.maxIndex(votes));
                    } else if (inst.classValue() == 0) {
                        model.pastNonDefectiveInstances.add(inst.copy());
                        model.superTrainOnInstanceImpl(inst);
                    } else {
                        model.trainOnInstance(inst);
                    }
                }
                long rescued = 0;
                double meanPositiveWeight = Double.NaN;
                if (model instanceof NAORB) {
                    NAORB na = (NAORB) model;
                    rescued = na.nRescued;
                    meanPositiveWeight = na.nPositiveTrained > 0 ? na.sumWeightPositive / na.nPositiveTrained : Double.NaN;
                }
                System.out.println(c + "," + seed + "," + bits + "," + rescued + "," + meanPositiveWeight);
            }
        }
    }
}
