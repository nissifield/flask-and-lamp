package org.flaskandlamp.child;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

/** Bounded, single-day document. Never accepts extra fields or coerces values. */
final class LearningDay {
    static final int MAX_BYTES = 96 * 1024;
    private static final Pattern PRIVATE = Pattern.compile(
        "[\\p{Cc}\\p{Cf}\\p{Cs}\\p{Zl}\\p{Zp}<>@]|https?://|www\\.|\\p{Nd}(?:[ ().-]*\\p{Nd}){7}",
        Pattern.CASE_INSENSITIVE);

    static final class Task {
        String title;
        int minutes;
    }

    LocalDate day;
    final List<Task> tasks = new ArrayList<>();
    String assessment, feedback;

    private LearningDay() {}

    static LearningDay read(InputStream input) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        byte[] chunk = new byte[4096];
        for (;;) {
            int n = input.read(chunk, 0, Math.min(chunk.length, MAX_BYTES + 1 - bytes.size()));
            if (n < 0) break;
            require(n != 0 && bytes.size() + n <= MAX_BYTES);
            bytes.write(chunk, 0, n);
        }
        String json = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes.toByteArray())).toString();
        return new Reader(json).document();
    }

    private static void require(boolean ok) throws IOException {
        if (!ok) throw new IOException("Invalid learning day");
    }

    // Android's JSONObject accepts duplicate keys and non-JSON syntax. This fixed
    // grammar consumes only the five public fields, with no arbitrary nesting.
    private static final class Reader {
        final String json;
        int index;

        Reader(String json) { this.json = json; }

        void spaces() {
            while (index < json.length() && " \t\r\n".indexOf(json.charAt(index)) >= 0) index++;
        }

        boolean take(char c) {
            spaces();
            if (index == json.length() || json.charAt(index) != c) return false;
            index++;
            return true;
        }

        char next() throws IOException {
            require(index < json.length());
            return json.charAt(index++);
        }

        String string() throws IOException {
            require(take('"'));
            StringBuilder result = new StringBuilder();
            for (;;) {
                char c = next();
                if (c == '"') return result.toString();
                require(c >= 0x20);
                if (c == '\\') {
                    c = next();
                    if (c == 'u') {
                        int code = 0;
                        for (int i = 0; i < 4; i++) {
                            char digit = next();
                            int value = Character.digit(digit, 16);
                            require(digit < 128 && value >= 0);
                            code = code * 16 + value;
                        }
                        c = (char)code;
                    } else {
                        // Other JSON escapes decode to forbidden control characters.
                        require(c == '"' || c == '\\' || c == '/');
                    }
                }
                result.append(c);
            }
        }

        String text(int limit) throws IOException {
            String value = string();
            require(value.codePointCount(0, value.length()) <= limit && !PRIVATE.matcher(value).find());
            return value;
        }

        String field(Set<String> seen) throws IOException {
            String key = string();
            require(seen.add(key) && take(':'));
            return key;
        }

        int minutes() throws IOException {
            spaces();
            char first = next();
            require(first >= '1' && first <= '9');
            int value = first - '0';
            while (index < json.length()) {
                char digit = json.charAt(index);
                if (digit < '0' || digit > '9') break;
                value = value * 10 + digit - '0';
                require(value <= 1440);
                index++;
            }
            return value;
        }

        Task task() throws IOException {
            require(take('{'));
            Set<String> keys = new HashSet<>();
            Task task = new Task();
            do {
                switch (field(keys)) {
                    case "title":
                        task.title = text(160);
                        require(!task.title.matches("[\\p{Zs}]*"));
                        break;
                    case "minutes": task.minutes = minutes(); break;
                    default: throw new IOException();
                }
            } while (take(','));
            require(keys.size() == 2 && take('}'));
            return task;
        }

        LearningDay document() throws IOException {
            LearningDay result = new LearningDay();
            require(take('{'));
            Set<String> keys = new HashSet<>();
            do {
                switch (field(keys)) {
                    case "schema": require("my-lamp-day-1".equals(string())); break;
                    case "day":
                        String date = string();
                        require(date.matches("[0-9]{4}-[0-9]{2}-[0-9]{2}"));
                        try { result.day = LocalDate.parse(date); }
                        catch (DateTimeException error) { throw new IOException(); }
                        require(result.day.getYear() > 0);
                        break;
                    case "tasks":
                        require(take('['));
                        do {
                            require(result.tasks.size() < 60);
                            result.tasks.add(task());
                        } while (take(','));
                        require(take(']'));
                        break;
                    case "assessment": result.assessment = text(400); break;
                    case "feedback": result.feedback = text(400); break;
                    default: throw new IOException();
                }
            } while (take(','));
            require(keys.size() == 5 && take('}'));
            spaces();
            require(index == json.length());
            return result;
        }
    }
}
