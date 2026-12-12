class Student {
    int count = 0;
    float rate;

    public static void main() {
        int age = 20;
        float grade = 85.5;
        int[] marks;
        marks[0] = 10 + 2 * 3;
        if (age >= 18)
            if (grade > 50) age = age + 1;
            else age = age - 1;
        while (age < 30) {
            age = age + 1;
        }
        for (int i = 0; i < 3; i = i + 1) {
            grade = (grade + i) / 2;
        }
        print(-age, 'A');
        Student.print(1, 'B');
    }

    static void print(int value, char tag) {
        return;
    }
}
