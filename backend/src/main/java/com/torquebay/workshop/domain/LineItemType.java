package com.torquebay.workshop.domain;

/**
 * Classifies an invoice or quotation line so parts and labour can be reported separately.
 */
public enum LineItemType {
    SERVICE,
    PART,
    LABOUR,
    OTHER
}
