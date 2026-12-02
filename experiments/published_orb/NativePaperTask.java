import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.Arrays;
import com.yahoo.labs.samoa.instances.Attribute;
import com.yahoo.labs.samoa.instances.DenseInstance;
import com.yahoo.labs.samoa.instances.Instance;
import com.yahoo.labs.samoa.instances.Instances;
import moa.classifiers.spdisc.meta.WFL_OO_ORB_Oza;
import moa.core.InstanceExample;
import moa.evaluation.FadingFactorEachClassPerformanceEvaluator;
import moa.options.ClassOption;
import moa.tasks.EvaluatePrequentialWFL;

/** Runs the archived task and evaluator without replacing their event logic. */
public class NativePaperTask {
    public static class NoProfilingORB extends WFL_OO_ORB_Oza {
        // Task-only RAM accounting is unused; tree memory management is retained.
        @Override
        public int measureByteSize() { return 0; }
    }

    static class SeededTask extends EvaluatePrequentialWFL {
        private final int seed;
        SeededTask(int seed) { this.seed = seed; }

        @Override
        protected Object getPreparedClassOption(ClassOption option) {
            Object prepared = super.getPreparedClassOption(option);
            if (option == learnerOption) {
                WFL_OO_ORB_Oza model = (WFL_OO_ORB_Oza) prepared;
                // The archive overwrites the requested seed during preparation.
                model.setRandomSeed(seed);
                model.resetLearning();
            }
            return prepared;
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 1 && args[0].equals("score")) {
            ArrayList<Attribute> attrs = new ArrayList<>();
            attrs.add(new Attribute("class", Arrays.asList("False", "True")));
            Instances schema = new Instances("saved-predictions", attrs, 0);
            schema.setClassIndex(0);
            FadingFactorEachClassPerformanceEvaluator evaluator =
                new FadingFactorEachClassPerformanceEvaluator();
            evaluator.alphaOption.setValue(0.99);
            evaluator.prepareForUse();
            evaluator.reset(2);
            BufferedReader input = new BufferedReader(new InputStreamReader(System.in));
            int n = 0;
            double sum0 = 0, sum1 = 0, sumG = 0;
            String line;
            while ((line = input.readLine()) != null) {
                String[] fields = line.split(",");
                if (fields.length != 2) throw new IllegalArgumentException("Expected truth,prediction");
                int y = Integer.parseInt(fields[0]), p = Integer.parseInt(fields[1]);
                if (y < 0 || y > 1 || p < 0 || p > 1) throw new IllegalArgumentException("Binary labels required");
                Instance inst = new DenseInstance(1.0, new double[] {y});
                inst.setDataset(schema);
                double[] votes = new double[2];
                votes[p] = 1;
                evaluator.addResult(new InstanceExample(inst), votes);
                double r0 = evaluator.getFractionCorrectlyClassified(0);
                double r1 = evaluator.getFractionCorrectlyClassified(1);
                sum0 += r0; sum1 += r1; sumG += Math.sqrt(r0 * r1); n++;
            }
            if (n == 0) throw new IllegalArgumentException("No predictions");
            double last0 = evaluator.getFractionCorrectlyClassified(0);
            double last1 = evaluator.getFractionCorrectlyClassified(1);
            System.out.println("{\"n\":" + n + ",\"paper_gmean_avg\":" + sumG / n
                + ",\"paper_recall_clean_avg\":" + sum0 / n
                + ",\"paper_recall_defect_avg\":" + sum1 / n
                + ",\"paper_gmean\":" + Math.sqrt(last0 * last1)
                + ",\"paper_recall_clean\":" + last0
                + ",\"paper_recall_defect\":" + last1 + "}");
            return;
        }
        if (args.length != 5 && args.length != 6)
            throw new IllegalArgumentException("Expected arff seed metrics.csv predictions.csv version [dense|profile]");
        if (args.length == 6 && !args[5].equals("dense") && !args[5].equals("profile"))
            throw new IllegalArgumentException("Unknown sampling check");
        SeededTask task = new SeededTask(Integer.parseInt(args[1]));
        if (!args[4].equals("v1.0") && !args[4].equals("V1.1"))
            throw new IllegalArgumentException("Unknown archived version");
        task.learnerOption.setValueViaCLIString(
            (args.length == 6 && args[5].equals("profile") ? "spdisc.meta.WFL_OO_ORB_Oza" : "NativePaperTask$NoProfilingORB")
            + " -i 15 -s 20 -t 0.99 -w 90"
            + (args[4].equals("V1.1") ? " -p 100;0.4;10;12;1.5;3" : ""));
        task.streamOption.setValueViaCLIString("ArffFileStream -f " + args[0] + " -c 15");
        task.evaluatorOption.setValueViaCLIString("FadingFactorEachClassPerformanceEvaluator -a 0.99");
        // Output sampling also performs costly model-size diagnostics. Predictions
        // and evaluator updates still occur at every commit, regardless of this.
        task.sampleFrequencyOption.setValue(args.length == 6 ? 1 : Integer.MAX_VALUE);
        task.dumpFileOption.setValue(args[2]);
        task.outputPredictionFileOption.setValue(args[3]);
        task.prepareForUse();
        task.doTask();
        System.out.println("NATIVE_TASK_DONE");
    }
}
