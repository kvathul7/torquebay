package com.torquebay.workshop.domain;

/**
 * Application roles. ADMIN sees everything, MANAGER runs the shop floor
 * and the money, STAFF only touches their own assigned work.
 */
public enum Role {
    ADMIN,
    MANAGER,
    STAFF
}
