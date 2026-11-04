package com.torquebay.workshop.web;

import com.torquebay.workshop.service.DashboardService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/dashboard")
@RequiredArgsConstructor
public class DashboardController {

    private final DashboardService dashboard;

    /** One call returns every tile, list and chart series on the home screen. */
    @GetMapping
    public DashboardService.Snapshot snapshot() {
        return dashboard.snapshot();
    }

    @GetMapping("/revenue-trend")
    public List<DashboardService.RevenuePoint> revenueTrend(
            @RequestParam(defaultValue = "14") int days) {
        return dashboard.revenueTrend(Math.min(Math.max(days, 1), 120));
    }

    @GetMapping("/jobs-by-status")
    public List<DashboardService.StatusCount> jobsByStatus() {
        return dashboard.jobsByStatus();
    }
}
