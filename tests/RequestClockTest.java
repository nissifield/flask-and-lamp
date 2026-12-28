package org.flaskandlamp.child;

/** Use elapsed milliseconds, independent of the phone's date, time zone and clock settings. */
public final class RequestClockTest {
    private static void expect(String expected, String actual) {
        if (!expected.equals(actual)) throw new AssertionError(actual);
    }

    public static void main(String[] args) {
        long received = 4_500_000L;
        RequestClock pending = new RequestClock("pending", 900, received);
        expect("Request expires in 15 min.", pending.text(received));
        expect("Request expires in a minute or less.", pending.text(received + 840_000));
        expect("", pending.text(received + 900_000));
        RequestClock decline = new RequestClock("declined", 300, received);
        expect("Check whether you can ask again in 5 min.", decline.text(received));
        expect("", decline.text(received + 300_000));
        RequestClock approval = new RequestClock("approved", 3000, received);
        expect("Extra time starts in 20 min.", approval.text(received));
        expect("Extra time starts in a minute or less.", approval.text(received + 1_199_999));
        expect("Extra time ends in 30 min.", approval.text(received + 1_200_000));
        expect("Extra time ends in a minute or less.", approval.text(received + 2_999_999));
        expect("", approval.text(received + 3_000_000));
        for (String state : new String[]{"approved", "declined", "pending", "none", "unknown"}) {
            for (long invalid : new long[]{0, -1, Long.MAX_VALUE, 3601})
                expect("", new RequestClock(state, invalid, received).text(received));
        }
        expect("", new RequestClock("none", 10, received).text(received));
        expect("", new RequestClock("pending", 901, received).text(received));
        expect("", new RequestClock("declined", 301, received).text(received));
        System.out.println("Child request timing passed");
    }
}
