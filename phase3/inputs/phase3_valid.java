class Calculator {
    int total = 0;
    float rate = 2;

    public static void main() {
        int a = 5;
        float b = a * 2;
        char grade = 'A';
        boolean done = false;
        String label = "sum: " + a;
        int[] values;
        values[0] = add(a, 3);
        b = scale(b) + values[0];
        if (done == false) {
            done = true;
        }
        for (int i = 0; i < 3; i = i + 1) {
            int total = i;
            total = total + 1;
        }
        { int i = 9; }
        int i = 1;
        Helper.show(label);
    }

    static int add(int x, int y) {
        return x + y;
    }

    static float scale(float v) {
        if (v > 10) {
            return v / 2;
        } else {
            return v;
        }
    }
}

class Helper {
    static void show(String text) {
        return;
    }
}
