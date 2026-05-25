'''
test-1(basic no error)
int main() {
    int a;
    int b;
    a = 5;
    b = 3 + 2;
    print(b);
    return a;
}

test-2 (for loop + function no error)
int square(int n) {
    int res;
    res = n * n;
    return res;
}

int main() {
    int i;
    int s;
    for (i = 1; i < 4; i = i + 1) {
        s = square(i);
        print(s);
    }
    return i;
}

Test 3 — Undeclared variable (semantic error)
int main() {
    x = 10;
    print(x);
    return x;
}

Test 4 — Missing semicolon (syntax error)
int main() {
    int a;
    a = 5
    return a;
}

Test 5 - Prime number check (complex program)
int main() {
    int n;
    int flag;
    int i;
    n = 17;
    flag = 0;

    if (n == 0 || n == 1) {
        flag = 1;
    }

    for (i = 2; i < n; i = i + 1) {
        if (n % i == 0) {
            flag = 1;
        }
    }

    if (flag == 0) {
        print(n);
    }

    return flag;
}

Example 1 — Basic Math
int main() {
    int a;
    int b;
    int result;
    a = 15;
    b = 4;
    result = a * b + 10;
    print(result);
    return result;
}

Example 2 — if-else
int main() {
    int age;
    age = 20;
    if (age >= 18) {
        print(age);
    } else {
        print(0);
    }
    return age;
}

Example 3 — while loop
int main() {
    int i;
    int sum;
    i = 1;
    sum = 0;
    while (i <= 5) {
        sum = sum + i;
        i = i + 1;
    }
    print(sum);
    return sum;
}

Example 4 — for loop
int main() {
    int i;
    for (i = 1; i <= 5; i = i + 1) {
        print(i);
    }
    return i;
}

Example 5 — Function call
int multiply(int x, int y) {
    int res;
    res = x * y;
    return res;
}

int main() {
    int ans;
    ans = multiply(6, 7);
    print(ans);
    return ans;
}

'''