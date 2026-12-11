// Line comments are discarded by default.
let distance = 12m;

/* Use --comments on the command line to retain this token. */
let time = 3s;
let speed = distance / time;

// Comment delimiters inside strings are ordinary text.
let message: text = "This is text: // and /* */";

/* Comments can sit between tokens without changing the expression. */
let offset = 1 /* adjustment */ + 2;

// This apparent code is ignored: let broken = ;
assert offset == 3;
print(message, speed);
