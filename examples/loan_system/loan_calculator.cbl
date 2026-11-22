       IDENTIFICATION DIVISION.
       PROGRAM-ID. LOANCALC.

       DATA DIVISION.
       WORKING-STORAGE SECTION.

       COPY "LOAN-RECORD.cpy".

       PROCEDURE DIVISION.

           DISPLAY "ENTER PRINCIPAL:"
           ACCEPT WS-PRINCIPAL

           DISPLAY "ENTER ANNUAL INTEREST RATE:"
           ACCEPT WS-ANNUAL-RATE

           DISPLAY "ENTER LOAN DURATION IN MONTHS:"
           ACCEPT WS-MONTHS

           IF WS-PRINCIPAL <= 0 OR WS-MONTHS <= 0
               DISPLAY "ERROR: INVALID LOAN PARAMETERS"
               STOP RUN
           END-IF

           COMPUTE WS-MONTHLY-RATE =
               WS-ANNUAL-RATE / 1200

           IF WS-MONTHLY-RATE = 0
               COMPUTE WS-MONTHLY-PAYMENT =
                   WS-PRINCIPAL / WS-MONTHS
           ELSE
               COMPUTE WS-POWER =
                   (1 + WS-MONTHLY-RATE) ** WS-MONTHS

               COMPUTE WS-MONTHLY-PAYMENT =
                   WS-PRINCIPAL * WS-MONTHLY-RATE
                   * WS-POWER / (WS-POWER - 1)
           END-IF

           DISPLAY "MONTHLY PAYMENT:"
                   WS-MONTHLY-PAYMENT

           STOP RUN.
