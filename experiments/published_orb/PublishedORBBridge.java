import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Arrays;
import com.yahoo.labs.samoa.instances.Attribute;
import com.yahoo.labs.samoa.instances.DenseInstance;
import com.yahoo.labs.samoa.instances.Instance;
import com.yahoo.labs.samoa.instances.Instances;
import com.yahoo.labs.samoa.instances.InstancesHeader;
import moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza;
import moa.core.Utils;

/** Calls Cabral et al.'s unmodified V1.1 binaries, DOI 10.5281/zenodo.2594681.
 * Python supplies label arrivals; the upstream waiting queue is bypassed to avoid
 * delaying a delivered label twice. Upstream safety, trees, positive buffering,
 * resampling and prediction bookkeeping are retained.
 */
public class PublishedORBBridge {
    public static void main(String[] args) throws Exception {
        ArrayList<Attribute> attrs = new ArrayList<>();
        String[] names = {"fix", "ns", "nd", "nf", "entropy", "la", "ld", "lt",
                          "ndev", "age", "nuc", "exp", "rexp", "sexp"};
        int[] featureOrder = {7, 0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13};
        for (String name : names) {
            attrs.add(name.equals("fix")
                ? new Attribute(name, Arrays.asList("False", "True")) : new Attribute(name));
        }
        attrs.add(new Attribute("class", Arrays.asList("clean", "defective")));
        attrs.add(new Attribute("author_ts"));
        Instances schema = new Instances("thesis", attrs, 0);
        schema.setClassIndex(14);
        WFL_OO_ORB_Oza model = new WFL_OO_ORB_Oza();
        model.ensembleSizeOption.setValue(20);
        model.theta.setValue(0.99);
        model.paramORB.setValue("100;0.4;10;12;1.5;3");
        model.setModelContext(new InstancesHeader(schema));
        model.prepareForUse();
        // This release randomises the seed in prepareForUse; set it afterwards.
        model.setRandomSeed(Integer.parseInt(args[0]));
        model.resetLearning();
        model.idxTimestamp = 15;
        model.setORBParam();
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in));
        String line;
        while ((line = in.readLine()) != null) {
            String[] f = line.split(",");
            if (f.length != 18) throw new IllegalArgumentException("Expected 18 fields");
            double[] values = new double[16];
            for (int j = 0; j < 14; j++) values[j] = Double.parseDouble(f[featureOrder[j] + 4]);
            values[14] = Double.parseDouble(f[3]);
            values[15] = Double.parseDouble(f[2]);
            Instance inst = new DenseInstance(1.0, values);
            inst.setDataset(schema);
            if (f[0].equals("P")) {
                if (!Double.isNaN(values[14])) throw new IllegalArgumentException("Prediction label must be missing");
                double[] votes = model.getVotesForInstance(inst);
                int prediction = votes.length == 0 ? 0 : Utils.maxIndex(votes);
                System.out.println(f[1] + "," + prediction);
            } else if (f[0].equals("T") && values[14] == 0) {
                model.pastNonDefectiveInstances.add(inst.copy());
                model.superTrainOnInstanceImpl(inst);
            } else if (f[0].equals("T") && values[14] == 1) {
                model.trainOnInstance(inst);
            } else {
                throw new IllegalArgumentException("Invalid event");
            }
        }
    }
}
