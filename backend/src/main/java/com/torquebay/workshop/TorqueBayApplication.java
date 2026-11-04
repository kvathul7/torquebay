package com.torquebay.workshop;

import com.torquebay.workshop.config.AppProperties;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.scheduling.annotation.EnableScheduling;
import org.springframework.transaction.annotation.EnableTransactionManagement;

/**
 * Entry point of the TorqueBay backend.
 *
 * In production this JAR is launched by the Electron main process with a
 * bundled Java 21 runtime, bound to loopback only, and handed the directory
 * that business data must live in:
 *
 *   java -jar torquebay-backend.jar \
 *        --server.port=8713 \
 *        --app.data-dir=C:/Users/x/AppData/Roaming/TorqueBay/data
 */
@SpringBootApplication
@EnableConfigurationProperties(AppProperties.class)
@EnableTransactionManagement
@EnableScheduling
public class TorqueBayApplication {

    public static void main(String[] args) {
        // Keep money/date formatting deterministic regardless of the Windows locale.
        System.setProperty("user.timezone", "Asia/Kolkata");
        System.setProperty("file.encoding", "UTF-8");
        SpringApplication.run(TorqueBayApplication.class, args);
    }
}
