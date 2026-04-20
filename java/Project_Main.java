import org.apache.spark.sql.*;
import static org.apache.spark.sql.functions.*;

import org.apache.spark.ml.*;
import org.apache.spark.ml.feature.*;
import org.apache.spark.ml.classification.*;
import org.apache.spark.ml.evaluation.*;

public class Project_Main {

    public static void main(String[] args)  throws Exception {

        SparkSession spark = SparkSession.builder()
                .appName("CricketWinnerPrediction")
                .getOrCreate();

        spark.sparkContext().setLogLevel("WARN");

        // ========== LOAD CSV FROM HDFS ==========
        Dataset<Row> df = spark.read()
                .option("header", "true")
                .option("inferSchema", "true")
                .csv("hdfs:///Project/json_to_csv/matches.csv");

        System.out.println("Loaded rows: " + df.count());

        // ===== drop missing winners =====
        df = df.na().drop(new String[]{"winner"});

        // ===== city fill NA =====
        df = df.na().fill("Unknown", new String[]{"city"});

        // ===== season_start =====
        df = df.withColumn("season_start",
                when(col("season").contains("/"),
                        split(col("season"), "/").getItem(0).cast("int"))
                        .otherwise(col("season").cast("int"))
        );

        // ===== home advantage =====
        df = df.withColumn("home_advantage",
                when(
                        (col("city").isin("Mumbai", "Delhi", "Kolkata", "Chennai")
                                .and(col("team1").equalTo("India")))
                                .or(col("city").isin("Sydney", "Melbourne", "Brisbane")
                                        .and(col("team1").equalTo("Australia")))
                                .or(col("city").isin("London", "Manchester", "Nottingham")
                                        .and(col("team1").equalTo("England")))
                                .or(col("city").isin("Lahore", "Karachi")
                                        .and(col("team1").equalTo("Pakistan"))),
                        1).otherwise(0)
        );

        // ===== neutral venue =====
        df = df.withColumn("is_neutral_venue",
                when(col("city").isin("Dubai","Abu Dhabi","Doha"), 1).otherwise(0)
        );

        System.out.println("Cleaned rows: " + df.count());

        // ===== Feature columns =====
        String[] categorical = {"team1", "team2", "venue", "city"};
        String[] numeric = {"season_start", "home_advantage", "is_neutral_venue"};

        // ===== StringIndexer for categorical =====
        String[] indexCols = new String[categorical.length];
        String[] oheCols = new String[categorical.length];

        StringIndexer[] indexers = new StringIndexer[categorical.length];

        for (int i = 0; i < categorical.length; i++) {
            indexCols[i] = categorical[i] + "_idx";
            oheCols[i] = categorical[i] + "_ohe";

            indexers[i] = new StringIndexer()
                    .setInputCol(categorical[i])
                    .setOutputCol(indexCols[i])
                    .setHandleInvalid("keep");
        }

        // ===== OneHotEncoder for indexed columns (Spark 3.x API) =====
        OneHotEncoder encoder = new OneHotEncoder()
                .setInputCols(indexCols)
                .setOutputCols(oheCols);

        // ===== Label indexer =====
        StringIndexer labelIndexer = new StringIndexer()
                .setInputCol("winner")
                .setOutputCol("label")
                .setHandleInvalid("keep");

        // ===== VectorAssembler =====
        VectorAssembler assembler = new VectorAssembler()
                .setInputCols(concatArrays(oheCols, numeric))
                .setOutputCol("features");

        // ===== Random Forest Classifier =====
        RandomForestClassifier rf = new RandomForestClassifier()
                .setLabelCol("label")
                .setFeaturesCol("features")
                .setNumTrees(200);

        // ===== Pipeline =====
        Pipeline pipeline = new Pipeline()
                .setStages(concatStages(indexers, new PipelineStage[]{
                        encoder,
                        labelIndexer,
                        assembler,
                        rf
                }));

        // ===== Train/Test Split =====
        Dataset<Row>[] splits = df.randomSplit(new double[]{0.8, 0.2}, 42);
        Dataset<Row> train = splits[0];
        Dataset<Row> test = splits[1];

        // ===== Train =====
        PipelineModel model = pipeline.fit(train);
        System.out.println("Training complete!");

        // ===== Predict =====
        Dataset<Row> predictions = model.transform(test);
        predictions.show(10, false);

        // ===== Evaluate =====
        MulticlassClassificationEvaluator evaluator =
                new MulticlassClassificationEvaluator()
                        .setLabelCol("label")
                        .setPredictionCol("prediction")
                        .setMetricName("accuracy");

        double accuracy = evaluator.evaluate(predictions);
        System.out.println("Accuracy: " + accuracy);

        // ===== Save Model to HDFS =====
        model.write().overwrite().save("hdfs:///Project/model/winner_model");

        System.out.println("Model saved to HDFS: /Project/model/winner_model");

        spark.stop();
    }

    // ===== Utility: concat string arrays =====
    public static String[] concatArrays(String[] a, String[] b) {
        String[] result = new String[a.length + b.length];
        System.arraycopy(a, 0, result, 0, a.length);
        System.arraycopy(b, 0, result, a.length, b.length);
        return result;
    }

    // ===== Utility: concat pipeline stages =====
    public static PipelineStage[] concatStages(PipelineStage[] a, PipelineStage[] b) {
        PipelineStage[] result = new PipelineStage[a.length + b.length];
        System.arraycopy(a, 0, result, 0, a.length);
        System.arraycopy(b, 0, result, a.length, b.length);
        return result;
    }
}
