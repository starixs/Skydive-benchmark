SELECT user, MAX(day) FROM visits WHERE day BETWEEN 1 AND 7 GROUP BY user HAVING MAX(day) <= 5;
