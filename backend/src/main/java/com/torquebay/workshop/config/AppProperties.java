package com.torquebay.workshop.config;

import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;

@Getter
@Setter
@ConfigurationProperties(prefix = "app")
public class AppProperties {

    /** Root folder for every piece of business data. Never inside the install dir. */
    private String dataDir;

    /** Optional folder holding the built React app; empty = serve from the JAR. */
    private String uiDir = "";

    /** Secret Electron passes on launch; when set, the API requires it as a header. */
    private String startupToken = "";
}
