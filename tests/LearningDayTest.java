package org.flaskandlamp.child;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Collections;

public final class LearningDayTest {
    private static final String TASK = "{\"minutes\":15,\"title\":\"Draw a bridge\"}";
    private static final String DAY = "{\"schema\":\"my-lamp-day-1\",\"day\":\"2028-02-29\"," +
        "\"assessment\":\"Bring a ruler\",\"tasks\":[" + TASK + "],\"feedback\":\"\"}";

    private static LearningDay read(String text) throws IOException {
        return LearningDay.read(new ByteArrayInputStream(text.getBytes(StandardCharsets.UTF_8)));
    }

    private static void reject(byte[] bytes) {
        try {
            LearningDay.read(new ByteArrayInputStream(bytes));
            throw new AssertionError("Accepted invalid document");
        } catch (IOException expected) {
            if (String.valueOf(expected.getMessage()).contains("private")) throw new AssertionError("Data leak");
        }
    }

    private static void reject(String text) {
        reject(text.getBytes(StandardCharsets.UTF_8));
    }

    public static void main(String[] args) throws IOException {
        LearningDay day = read(DAY);
        if (!"2028-02-29".equals(day.day.toString()) || !day.feedback.isEmpty() ||
                !"Bring a ruler".equals(day.assessment) || day.tasks.get(0).minutes != 15 ||
                !"Draw a bridge".equals(day.tasks.get(0).title)) throw new AssertionError();
        String title = String.join("", Collections.nCopies(160, "🎨"));
        String note = String.join("", Collections.nCopies(400, "学"));
        String longDay = DAY.replace(TASK, String.join(",", Collections.nCopies(60, TASK)))
            .replace("15", "1440").replace("Draw a bridge", title).replace("Bring a ruler", note);
        if (read(longDay).tasks.size() != 60) throw new AssertionError();
        reject(longDay.replace(title, title + "a"));
        reject(longDay.replace(note, note + "a"));
        reject(DAY.replace(TASK, String.join(",", Collections.nCopies(61, TASK))));
        read(DAY.replace("15", "1").replace("Draw a bridge", "Read \\\"故事\\\" \\ud83c\\udfa8"));
        for (String bad : new String[]{"0", "1441", "-1", "01", "+1", "1e1", "1.0", "\"15\"", "true", "null",
                "99999999999999999999999"}) reject(DAY.replace("15", bad));
        for (String date : new String[]{"2027-02-29", "0000-01-01", "2028-2-29", "2028-02-30", "0000", "2028-01-01Z"})
            reject(DAY.replace("2028-02-29", date));
        for (String word : new String[]{"private@example.invalid", "WWW.example", "https://example.invalid", "<b>",
                "1234-5678", "１２３４ ５６７８", "A\\u0000", "\\ud800", "\\udead", "x\\n", "a\t", "\u2028", "\u202E", "\\x0a"}) {
            reject(DAY.replace("Draw a bridge", word));
            reject(DAY.replace("Bring a ruler", word));
        }
        for (String empty : new String[]{"", " ", "\u00a0", "\u3000"}) reject(DAY.replace("Draw a bridge", empty));
        for (String invalid : new String[]{"", "[]", DAY + "{}", DAY.replace("day-1", "day-2"), DAY.replace(TASK, ""),
                DAY.replace(TASK, TASK + ","), DAY.replace(TASK, "{\"title\":\"a\"}"),
                DAY.replace("\"minutes\"", "\"id\":7,\"minutes\""), DAY.replace("15,", "15,\"minutes\":2,"),
                DAY.replace("feedback", "name"), DAY.replace("feedback", "\\u0064ay"),
                DAY.replace("\"tasks\"", "\"name\":\"private\",\"tasks\""), DAY.replace("\"day\"", "'day'"),
                DAY.replace("\"day\"", "\"day\":\"2028-02-29\",\"\\u0064ay\""),
                DAY.replace(",\"feedback\":\"\"", ""), DAY.replace(":\"\"}", ":null}")}) reject(invalid);
        byte[] bytes = DAY.getBytes(StandardCharsets.UTF_8);
        byte[] max = Arrays.copyOf(bytes, LearningDay.MAX_BYTES);
        Arrays.fill(max, bytes.length, max.length, (byte)' ');
        LearningDay.read(new ByteArrayInputStream(max));
        reject(Arrays.copyOf(max, max.length + 1));
        bytes[DAY.indexOf("Draw")] = (byte)0xff;
        reject(bytes);
        System.out.println("Learning day validation passed");
    }
}
