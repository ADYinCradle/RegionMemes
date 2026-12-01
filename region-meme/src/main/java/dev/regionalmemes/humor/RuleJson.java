package dev.regionalmemes.humor;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import java.util.List;
import java.util.Locale;
import java.util.function.Function;
import net.minecraft.resources.Identifier;

record RuleJson(JsonObject object) {
    static RuleJson of(JsonElement value) { return new RuleJson(value.getAsJsonObject()); }
    boolean has(String key) { return object.has(key); }
    String string(String key) {
        var value = object.get(key);
        if (value == null || !value.isJsonPrimitive() || !value.getAsJsonPrimitive().isString()
                || value.getAsString().isBlank()) throw new IllegalArgumentException("Expected " + key);
        return value.getAsString();
    }
    String string(String key, String fallback) { return has(key) ? string(key) : fallback; }
    Identifier id(String key) { return Identifier.parse(string(key)); }
    boolean flag(String key) {
        if (!has(key)) return false;
        var value = object.get(key).getAsJsonPrimitive();
        if (!value.isBoolean()) throw new IllegalArgumentException("Expected boolean " + key);
        return value.getAsBoolean();
    }
    int integer(String key, int fallback, int min, int max) {
        double value = number(key, fallback, min, max);
        if (value != (int) value) throw new IllegalArgumentException("Expected integer " + key);
        return (int) value;
    }
    double number(String key, double fallback, double min, double max) {
        if (!has(key)) return fallback;
        var value = object.get(key).getAsJsonPrimitive();
        if (!value.isNumber() || !Double.isFinite(value.getAsDouble())
                || value.getAsDouble() < min || value.getAsDouble() > max) {
            throw new IllegalArgumentException("Out of range " + key);
        }
        return value.getAsDouble();
    }
    <T extends Enum<T>> T choice(String key, String fallback, Class<T> type) {
        return Enum.valueOf(type, string(key, fallback).toUpperCase(Locale.ROOT));
    }
    <T> List<T> list(String key, Function<JsonElement, T> convert) {
        return has(key) ? object.getAsJsonArray(key).asList().stream().map(convert).toList() : List.of();
    }
    List<Identifier> ids(String key) { return list(key, value -> Identifier.parse(value.getAsString())); }
    List<RuleJson> objects(String key) { return list(key, RuleJson::of); }
    RuleJson child(String key) { return of(object.get(key)); }
}
