package com.torquebay.workshop.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import java.time.LocalDate;
import java.time.LocalDateTime;

/**
 * A planned social media post.
 */
@Entity
@Table(name = "content_calendar")
@Getter
@Setter
@NoArgsConstructor
public class ContentCalendarEntry {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private LocalDate scheduledDate;

    private String channel;

    private String title;

    private String content;

    private Long jobCardId;

    private boolean posted;

    private LocalDateTime createdAt;

}
