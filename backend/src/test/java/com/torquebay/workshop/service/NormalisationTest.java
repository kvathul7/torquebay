package com.torquebay.workshop.service;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import static org.junit.jupiter.api.Assertions.assertEquals;

@DisplayName("Phone and registration normalisation")
class NormalisationTest {

    @ParameterizedTest
    @DisplayName("registration numbers compare the same however they are typed")
    @CsvSource({
            "KL 14 AB 1234, KL14AB1234",
            "kl14ab1234,    KL14AB1234",
            "KL-14-AB-1234, KL14AB1234",
            "  kl 14 ab 1234  , KL14AB1234",
            "KL14AB1234,    KL14AB1234"
    })
    void registration(String input, String expected) {
        assertEquals(expected, VehicleService.normaliseRegistration(input));
    }

    @Test
    @DisplayName("a null registration becomes empty rather than throwing")
    void nullRegistration() {
        assertEquals("", VehicleService.normaliseRegistration(null));
    }

    @ParameterizedTest
    @DisplayName("phone numbers keep their digits and any leading plus")
    @CsvSource({
            "98 470 11223,  9847011223",
            "+91 98470 11223, +919847011223",
            "0484-2345678,  04842345678",
            "9847011223,    9847011223"
    })
    void phone(String input, String expected) {
        assertEquals(expected, CustomerService.normalisePhone(input));
    }

    @Test
    @DisplayName("a null phone becomes empty rather than throwing")
    void nullPhone() {
        assertEquals("", CustomerService.normalisePhone(null));
    }
}
